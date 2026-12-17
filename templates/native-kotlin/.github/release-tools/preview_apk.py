#!/usr/bin/env python3
"""Sign a non-production Release Preview with one disposable key."""
import argparse
import hashlib
import os
from pathlib import Path
import secrets
import shutil

import release_apk as apk
import signing_security as security


def sign(source, output, sdk, app_id, build_tools="36.0.0"):
    security.guard_branch(os.environ)
    if not app_id.endswith(".preview"):
        raise ValueError("Release Preview requires an isolated .preview application ID")
    if output.name != "app-release.apk" or output.exists() or output.is_symlink():
        raise ValueError("Choose a new app-release.apk output")
    if source.is_symlink() or not source.is_file():
        raise ValueError("Expected an actual Preview APK input")
    apk.inspect_zip(source)
    tools = sdk / "build-tools" / build_tools
    align, signer = apk.executable(tools / "zipalign"), apk.executable(tools / "apksigner")
    analyzer = apk.executable(sdk / "cmdline-tools/latest/bin/apkanalyzer")
    env = security.clean_env(os.environ)
    code, version = apk.verify_manifest(apk.run(analyzer, "manifest", "print", source, capture=True, env=env), app_id)
    if not code.isdecimal() or int(code) <= 0:
        raise ValueError("Invalid preview version code")
    with security.private_temp() as temp:
        key = temp / "preview.p12"
        cert = temp / "preview.der"
        signed = temp / "app-release.apk"
        aligned = temp / "aligned.apk"
        password = secrets.token_hex(32)
        security.mask_ci(password)
        sign_env = dict(env, APE_EPHEMERAL_PASSWORD=password)
        apk.run("keytool", "-genkeypair", "-storetype", "PKCS12", "-keystore", key,
                "-alias", "preview", "-keyalg", "RSA", "-keysize", "3072",
                "-validity", "10000", "-dname", "CN=Disposable APK Preview",
                "-storepass:env", "APE_EPHEMERAL_PASSWORD", "-keypass:env", "APE_EPHEMERAL_PASSWORD",
                "-noprompt", env=sign_env, quiet=True)
        key.chmod(0o600)
        apk.run("keytool", "-exportcert", "-keystore", key, "-alias", "preview",
                "-storepass:env", "APE_EPHEMERAL_PASSWORD", "-file", cert, env=sign_env, quiet=True)
        expected = hashlib.sha256(cert.read_bytes()).hexdigest()
        apk.run(align, "-P", "16", "-f", "4", source, aligned, env=env)
        apk.run(signer, "sign", "--ks", key, "--ks-key-alias", "preview",
                "--ks-pass", "env:APE_EPHEMERAL_PASSWORD", "--key-pass", "env:APE_EPHEMERAL_PASSWORD",
                "--out", signed, aligned, env=sign_env, quiet=True)
        key.unlink()
        del sign_env, password
        apk.run(align, "-c", "-P", "16", "4", signed, env=env)
        apk.verify_cert(apk.run(signer, "verify", "--verbose", "--print-certs", signed, capture=True, env=env), expected)
        if apk.verify_manifest(apk.run(analyzer, "manifest", "print", signed, capture=True, env=env), app_id) != (code, version):
            raise ValueError("Preview metadata changed during signing")
        apk.inspect_zip(signed)
        with signed.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as out, signed.open("rb") as src:
            shutil.copyfileobj(src, out)
    print(f"APE_EPHEMERAL_PREVIEW_VERIFIED {expected} {digest}")
    print(f"Preview: {app_id} {version} ({code}); reinstall may be required; local data may be lost.")
    return expected, digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("app_id")
    args = parser.parse_args()
    os.umask(0o077)
    sign(**vars(args))
