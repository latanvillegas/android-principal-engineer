import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "templates/native-kotlin/.github/release-tools"
sys.path.insert(0, str(TOOLS))
import preview_apk as P


@unittest.skipUnless(shutil.which("keytool"), "JDK keytool required for real certificate test")
class EphemeralPreviewTests(unittest.TestCase):
    def test_real_keys_are_distinct_and_cleaned_on_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = root / "runner"
            runner.mkdir()
            source = root / "input.apk"
            source.write_bytes(b"simulated APK input")
            certs = []
            actual_run = P.apk.run
            manifest = '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.example.app.preview" android:versionCode="1" android:versionName="1"><application/></manifest>'

            def commands(*args, **kw):
                if args[0] == "keytool":
                    result = actual_run(*args, **kw)
                    key = Path(args[args.index("-keystore")+1])
                    self.assertTrue(key.is_relative_to(runner))
                    if "-exportcert" in args:
                        certs.append(hashlib.sha256(Path(args[args.index("-file")+1]).read_bytes()).hexdigest())
                    else:
                        self.assertIn("3072", args)
                        self.assertIn("PKCS12", args)
                    return result
                if args[1] == "manifest":
                    return manifest
                if args[1] == "-P":
                    shutil.copyfile(args[-2], args[-1])
                if args[1] == "sign":
                    if len(certs) == 3:
                        raise subprocess.CalledProcessError(1, ["simulated apksigner failure"])
                    output = Path(args[args.index("--out")+1])
                    output.write_bytes(b"simulated signed APK")
                if args[1] == "verify":
                    return "Signer #1 certificate SHA-256 digest: " + certs[-1]
                return None

            with patch.dict(os.environ, {"GITHUB_ACTIONS":"true","RUNNER_TEMP":str(runner)}, clear=True), patch.object(P.apk, "run", side_effect=commands), patch.object(P.apk,"inspect_zip"), patch.object(P.security, "mask_ci"):
                for i in range(2):
                    output = root / str(i) / "app-release.apk"
                    cert, _ = P.sign(source, output, root, "org.example.app.preview")
                    self.assertEqual(cert, certs[-1])
                    self.assertEqual(list(runner.iterdir()), [])
                self.assertNotEqual(certs[0], certs[1])
                with self.assertRaises(subprocess.CalledProcessError):
                    P.sign(source, root/"failed"/"app-release.apk", root, "org.example.app.preview")
                self.assertEqual(list(runner.iterdir()), [])
                self.assertFalse((root/"failed").exists())

    def test_production_credentials_and_package_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for env, appid in [({"ANDROID_KEYSTORE_BASE64":"fixture"}, "org.example.app.preview"), ({}, "org.example.app")]:
                with patch.dict(os.environ, env, clear=True), self.assertRaises(ValueError):
                    P.sign(root/"input.apk", root/"app-release.apk", root, appid)
