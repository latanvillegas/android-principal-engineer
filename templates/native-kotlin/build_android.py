#!/usr/bin/env python3
"""Build and stage exactly one selected Android artifact from a trusted generated project."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.github/release-tools'))
import check_wrapper
import release_apk

APP_ID = '__APP_ID__'
GRADLE_VERSION = '9.7.0'
BUILD_TOOLS = '36.0.0'
TASKS = {
    'release': (':app:testReleaseUnitTest', ':app:lintRelease', ':app:assembleRelease'),
    'debug': (':app:assembleDebug',),
    'aab': (':app:testReleaseUnitTest', ':app:lintRelease', ':app:bundleRelease'),
}
SIGNING_VARS = ('ANDROID_KEYSTORE_BASE64', 'ANDROID_KEYSTORE_PASSWORD',
                'ANDROID_KEY_ALIAS', 'ANDROID_KEY_PASSWORD', 'EXPECTED_CERT_SHA256')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args, env=None, capture=False):
    return subprocess.run([str(x) for x in args], cwd=ROOT, env=env, check=True,
                          timeout=2400, text=True, stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.STDOUT if capture else None).stdout


def clean_env():
    return {k: v for k, v in os.environ.items() if k not in SIGNING_VARS}


def sdk_path(value):
    path = value or os.environ.get('ANDROID_HOME') or os.environ.get('ANDROID_SDK_ROOT')
    require(path, 'Android SDK not found; configure ANDROID_HOME or --sdk')
    sdk = Path(path).expanduser().resolve()
    require((sdk / 'platforms/android-36/android.jar').is_file(), 'Missing stable Android SDK platform 36')
    tools = sdk / 'build-tools' / BUILD_TOOLS
    require(all(release_apk.executable(tools / n).is_file() for n in ('apksigner', 'zipalign')),
            'Missing Android Build Tools ' + BUILD_TOOLS)
    require(release_apk.executable(sdk / 'cmdline-tools/latest/bin/apkanalyzer').is_file(),
            'Missing Android SDK command-line tools (apkanalyzer)')
    return sdk


def gradle_command():
    jar = ROOT / 'gradle/wrapper/gradle-wrapper.jar'
    properties = jar.with_name('gradle-wrapper.properties')
    if jar.exists() or properties.exists():
        check_wrapper.verify(ROOT)
        require('gradle-' + GRADLE_VERSION + '-bin.zip' in properties.read_text(),
                'Generated project requires its pinned Gradle version')
        java = shutil.which('java')
        require(java, 'Java is unavailable')
        return [java, '-classpath', str(jar), 'org.gradle.wrapper.GradleWrapperMain']
    gradle = shutil.which('gradle')
    require(gradle, 'Install pinned Gradle ' + GRADLE_VERSION + ' or a verified wrapper')
    info = run([gradle, '--version'], env=clean_env(), capture=True)
    require(re.search(r'(?m)^Gradle ' + re.escape(GRADLE_VERSION) + r'\s*$', info),
            'Installed Gradle does not match pinned version')
    return [gradle]


def compile_selected(kind, sdk, profile=True):
    env = clean_env()
    env['ANDROID_HOME'] = str(sdk)
    env['ANDROID_SDK_ROOT'] = str(sdk)
    diagnostics = ['--no-scan'] + (['--profile'] if profile else [])
    run(gradle_command() + ['--no-daemon', '--no-configuration-cache', '--build-cache',
                            *diagnostics, '-PapeArtifact=' + kind, *TASKS[kind]], env=env)


def fingerprint_from_keytool(text):
    matches = re.findall(r'(?m)^\s*SHA256:\s*([0-9A-Fa-f:]+)\s*$', text)
    require(len(matches) == 1, 'Expected one signing certificate fingerprint')
    return release_apk.fingerprint(matches[0].replace(':', ''))


def local_key_dir():
    return Path.home() / '.android-principal-engineer' / 'keys' / APP_ID


def check_private(path, directory=False):
    require(not path.is_symlink() and (path.is_dir() if directory else path.is_file()),
            'Signing material is missing or is not a regular private file/directory')
    require(path.stat().st_uid == os.getuid() and not path.stat().st_mode & 0o077,
            'Signing material must be owned by this user with private permissions')


def create_new_key():
    """Explicit opt-in for a never-published new app, not for existing signers."""
    require(os.name == 'posix' and os.environ.get('CI') != 'true',
            'Local key provisioning requires a trusted POSIX host; use the authorized credential store otherwise')
    directory = local_key_dir()
    parent = directory.parent
    for folder in (parent.parent, parent):
        folder.mkdir(mode=0o700, exist_ok=True)
        check_private(folder, directory=True)
    require(not directory.exists() and not directory.is_symlink(), 'A local signing identity already exists; never replace it')
    keytool = shutil.which('keytool')
    require(keytool, 'JDK keytool is required')
    password = secrets.token_urlsafe(36)
    env = clean_env()
    env['APE_NEW_KEY_PASSWORD'] = password
    with tempfile.TemporaryDirectory(dir=parent) as temporary:
        temporary = Path(temporary)
        key = temporary / 'release.p12'
        run([keytool, '-genkeypair', '-storetype', 'PKCS12', '-keystore', key,
             '-storepass:env', 'APE_NEW_KEY_PASSWORD', '-keypass:env', 'APE_NEW_KEY_PASSWORD',
             '-alias', 'release', '-keyalg', 'RSA', '-keysize', '3072', '-validity', '10000',
             '-dname', 'CN=' + APP_ID, '-noprompt'], env=env, capture=True)
        key.chmod(0o600)
        info = run([keytool, '-J-Duser.language=en', '-J-Duser.country=US',
                    '-list', '-v', '-keystore', key, '-alias', 'release',
                    '-storepass:env', 'APE_NEW_KEY_PASSWORD'], env=env, capture=True)
        cert = fingerprint_from_keytool(info)
        # Reserve an identity once. Never overwrite or rotate an established key.
        directory.mkdir(mode=0o700)
        try:
            os.replace(key, directory / 'release.p12')
            fd = os.open(directory / 'credentials.json', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as handle:
                json.dump({'password': password, 'certificate': cert, 'alias': 'release'}, handle)
        except BaseException:
            # Keep any reserved/partial key for operator recovery, never replace it silently.
            raise
    print('Created persistent local release identity; securely back it up outside the repository.')


def signing_inputs(new_key=False):
    present = [bool(os.environ.get(k)) for k in SIGNING_VARS]
    if new_key:
        require(not any(present), 'Do not create a key when existing signing inputs are configured')
        create_new_key()
    if not any(present) and os.name == 'posix' and os.environ.get('CI') != 'true':
        directory = local_key_dir()
        if directory.exists():
            for folder in (directory.parent.parent, directory.parent, directory):
                check_private(folder, directory=True)
            key, credentials = directory/'release.p12', directory/'credentials.json'
            check_private(key)
            check_private(credentials)
            record = json.loads(credentials.read_text())
            require(isinstance(record.get('password'), str) and bool(record['password'])
                    and record.get('alias') == 'release', 'Invalid local signing record')
            cert = release_apk.fingerprint(record['certificate'])
            os.environ.update(ANDROID_KEYSTORE_BASE64=base64.b64encode(key.read_bytes()).decode('ascii'),
                              ANDROID_KEYSTORE_PASSWORD=record['password'], ANDROID_KEY_ALIAS='release',
                              ANDROID_KEY_PASSWORD=record['password'], EXPECTED_CERT_SHA256=cert)
    require(all(os.environ.get(k) for k in SIGNING_VARS),
            'Missing persistent release signing inputs. Configure existing signer; use --new-key only for an authorized never-published new app.')
    return release_apk.fingerprint(os.environ['EXPECTED_CERT_SHA256'])


def only_file(directory, suffix, name):
    items = sorted(directory.rglob('*' + suffix))
    require(len(items) == 1 and items[0].name == name and not items[0].is_symlink(),
            'Expected exactly one ' + name)
    return items[0]


def package_selected(kind, sdk, output):
    require(not output.exists() and not output.is_symlink(), 'Output path already exists; choose a fresh directory')
    require(output.parent.is_dir(), 'Output parent must exist')
    if kind == 'release':
        signing_inputs()
        args = SimpleNamespace(input_dir=ROOT/'app/build/outputs/apk/release',
                               output_dir=output, sdk=sdk, application_id=APP_ID,
                               local=os.environ.get('GITHUB_ACTIONS') != 'true', build_tools=BUILD_TOOLS)
        release_apk.release(args)
        return output/'app-release.apk'
    if kind == 'debug':
        source = only_file(ROOT/'app/build/outputs/apk/debug', '.apk', 'app-debug.apk')
        release_apk.inspect_zip(source)
        signer = release_apk.executable(sdk/'build-tools'/BUILD_TOOLS/'apksigner')
        run([signer, 'verify', '--verbose', source], env=clean_env())
        output.mkdir()
        shutil.copyfile(source, output/source.name)
        return output/source.name
    # AAB is reachable only through explicit selection; sign outside Gradle.
    expected = signing_inputs()
    source = only_file(ROOT/'app/build/outputs/bundle/release', '.aab', 'app-release.aab')
    jarsigner, keytool = shutil.which('jarsigner'), shutil.which('keytool')
    require(jarsigner and keytool, 'JDK jarsigner and keytool are required for AAB signing')
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        temporary = Path(temporary)
        key, signed = temporary/'release-key', temporary/'app-release.aab'
        with key.open('xb') as handle:
            os.chmod(key, 0o600)
            handle.write(base64.b64decode(os.environ['ANDROID_KEYSTORE_BASE64'], validate=True))
        env = clean_env()
        for name in ('ANDROID_KEYSTORE_PASSWORD', 'ANDROID_KEY_PASSWORD'):
            env[name] = os.environ[name]
        run([jarsigner, '-keystore', key, '-storepass:env', 'ANDROID_KEYSTORE_PASSWORD',
             '-keypass:env', 'ANDROID_KEY_PASSWORD', '-signedjar', signed, source,
             os.environ['ANDROID_KEY_ALIAS']], env=env, capture=True)
        key.unlink()
        check = run([jarsigner, '-J-Duser.language=en', '-J-Duser.country=US', '-verify', '-verbose', signed],
                    env=clean_env(), capture=True)
        require('jar verified.' in check.lower() and 'unsigned entries' not in check.lower(),
                'AAB signature verification failed')
        cert = run([keytool, '-J-Duser.language=en', '-J-Duser.country=US', '-printcert', '-jarfile', signed],
                   env=clean_env(), capture=True)
        require(fingerprint_from_keytool(cert) == expected, 'AAB signer mismatch')
        output.mkdir()
        shutil.copyfile(signed, output/signed.name)
    return output/'app-release.aab'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--format', choices=tuple(TASKS), default='release')
    parser.add_argument('--phase', choices=('all', 'build', 'package'), default='all',
                        help='build/package are internal phases for authorized CI')
    profile_options = parser.add_mutually_exclusive_group()
    profile_options.add_argument('--profile-build', dest='profile_build', action='store_true', help='Local Gradle HTML profile (default for compilation); no external Build Scan')
    profile_options.add_argument('--no-profile-build', dest='profile_build', action='store_false', help='Disable local profiling for this build')
    parser.set_defaults(profile_build=None)
    parser.add_argument('--sdk')
    parser.add_argument('--output', type=Path, default=ROOT/'dist')
    parser.add_argument('--new-key', action='store_true', help='Provision a persistent local key only for an authorized never-published new app')
    args = parser.parse_args()
    try:
        require(args.phase == 'all' or os.environ.get('GITHUB_ACTIONS') == 'true',
                'Separate internal phases are for CI only')
        require(not args.new_key or (args.format != 'debug' and args.phase == 'all'),
                'New signing key requires a complete release/AAB build')
        require(args.profile_build is not True or args.phase != 'package', 'Profiling requires compilation, not signing/package only')
        sdk = sdk_path(args.sdk)
        output = args.output.expanduser().absolute()
        if args.phase != 'build':
            require(not output.exists() and not output.is_symlink(), 'Output path exists; choose a fresh directory')
            require(output.parent.is_dir(), 'Output parent must exist')
            if args.format != 'debug':
                signing_inputs(args.new_key)
        if args.phase != 'package':
            compile_selected(args.format, sdk, profile=args.profile_build is not False)
        if args.phase != 'build':
            artifact = package_selected(args.format, sdk, output)
            print('Artifact:', artifact)
            print('SHA-256:', hashlib.sha256(artifact.read_bytes()).hexdigest())
            print('Bytes:', artifact.stat().st_size)
        else:
            print('Internal build completed; no deliverable has been staged')
        return 0
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        # Never print command arguments, credential values or raw signing output.
        print('Build failed: ' + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
