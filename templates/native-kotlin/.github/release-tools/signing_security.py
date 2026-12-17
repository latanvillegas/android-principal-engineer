#!/usr/bin/env python3
"""Private temporary signing storage and known-secret guards, not a sandbox."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile

SIGNING_NAMES = frozenset({
    "ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS",
    "ANDROID_KEY_PASSWORD", "EXPECTED_CERT_SHA256", "ANDROID_TRANSPORT_PRIVATE_KEY",
    "TRANSPORT_PRIVATE_KEY", "APE_NEW_KEY_PASSWORD", "ANDROID_KEYSTORE_PATH",
    "ANDROID_KEYSTORE_FILE", "ANDROID_SIGNING_STORE_FILE",
    "ANDROID_SIGNING_STORE_PASSWORD", "ANDROID_SIGNING_KEY_PASSWORD",
    "ANDROID_SIGNING_KEY_ALIAS", "KEYSTORE_PASSWORD", "KEY_PASSWORD",
    "KEYSTORE_BASE64", "KEYSTORE_PATH",
    "PREVIEW_KEYSTORE", "PREVIEW_KEYSTORE_BASE64", "PREVIEW_KEYSTORE_PASSWORD", "PREVIEW_PASSWORD", "APE_EPHEMERAL_PASSWORD",
})
SCAN_NAMES = frozenset({
    "GH_TOKEN", "GITHUB_TOKEN", "NPM_TOKEN", "NODE_AUTH_TOKEN", "MAVEN_PASSWORD",
    "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AZURE_CLIENT_SECRET",
    "GOOGLE_APPLICATION_CREDENTIALS", "DEVELOCITY_ACCESS_KEY",
})
PRIVATE_ROOT = "ape-signing-private"


def known_signing_name(name):
    upper = name.upper()
    return upper in SIGNING_NAMES or (
        upper.startswith("ORG_GRADLE_PROJECT_") and
        bool(re.search(r"SIGN|KEYSTORE|KEY_PASSWORD|STORE_PASSWORD", upper))
    )


def clean_env(env):
    return {key: value for key, value in env.items() if not known_signing_name(key)}


def guard_branch(env, scan=False):
    if any(value and (known_signing_name(key) or (scan and key.upper() in SCAN_NAMES))
           for key, value in env.items()):
        raise ValueError("Known sensitive build environment detected; isolate credentials before branch compilation or scan")


def runner_root(env):
    value = env.get("RUNNER_TEMP")
    if not value:
        raise ValueError("RUNNER_TEMP is required for CI signing")
    path = Path(value)
    if not path.is_absolute() or path.is_symlink() or not path.is_dir():
        raise ValueError("Invalid trusted runner temporary directory")
    path = path.resolve(strict=True)
    if path == Path(path.anchor):
        raise ValueError("Invalid runner temporary root")
    cache = env.get("GRADLE_USER_HOME") or str(Path.home()/".gradle")
    for name in (env.get("GITHUB_WORKSPACE"), cache):
        if name:
            forbidden = Path(name).resolve()
            if path == forbidden or path.is_relative_to(forbidden):
                raise ValueError("Runner temporary directory overlaps workspace or Gradle cache")
    return path


def private_root(env, create=False):
    root = runner_root(env)/PRIVATE_ROOT
    if create:
        root.mkdir(mode=0o700, exist_ok=True)
    if not root.exists() and not root.is_symlink():
        return root
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("Unsafe signing temporary directory")
    if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise ValueError("Signing temporary directory must be private and owned by runner")
    return root


@contextmanager
def private_temp(env=None):
    env = os.environ if env is None else env
    root = private_root(env, create=True) if env.get("GITHUB_ACTIONS") == "true" else None
    try:
        with tempfile.TemporaryDirectory(prefix="ape-sign-", dir=root) as directory:
            yield Path(directory)
    finally:
        if root is not None:
            try:
                root.rmdir()
            except OSError:
                pass  # CI cleanup handles interrupted operations.


def cleanup_ci(env=None):
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") != "true":
        raise ValueError("CI cleanup requires GitHub Actions")
    root = private_root(env)
    if root.exists():
        shutil.rmtree(root)
    if root.exists() or root.is_symlink():
        raise ValueError("Signing temporary cleanup incomplete")


def write_private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)


def mask_ci(value, env=None, stream=None):
    """Register actual sensitive values using the trusted runner command channel."""
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") != "true" or not value or not value.strip():
        return
    escaped = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print("::add-mask::" + escaped, file=sys.stdout if stream is None else stream, flush=True)


def mask_pem_components(value, env=None):
    for line in value.splitlines():
        line = line.strip()
        if len(line) >= 16 and not line.startswith("-----"):
            mask_ci(line, env)


def main():
    try:
        if sys.argv[1:] == ["cleanup"]:
            cleanup_ci()
        elif sys.argv[1:] == ["guard-branch"]:
            guard_branch(os.environ)
        elif sys.argv[1:] == ["guard-scan"]:
            guard_branch(os.environ, scan=True)
        else:
            raise ValueError("Unsupported signing security operation")
    except (ValueError, OSError):
        print("Build security guard failed; review trusted environment without exposing secrets.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
