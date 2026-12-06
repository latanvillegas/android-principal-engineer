import importlib.util
import io
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT/"templates/native-kotlin/.github/release-tools"
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(ROOT/"scripts"))
import signing_security as S
import release_apk as A
import transfer as T
import create_project

class BuildSecurityTests(unittest.TestCase):
    def test_ci_private_storage_and_cleanup_on_exception(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner=Path(tmp)
            env={"GITHUB_ACTIONS":"true","RUNNER_TEMP":str(runner)}
            with self.assertRaisesRegex(RuntimeError,"fixture failure"):
                with S.private_temp(env) as folder:
                    self.assertTrue(folder.is_relative_to(runner))
                    key=folder/"release.jks"
                    S.write_private(key,b"fixture")
                    if os.name=="posix":
                        self.assertEqual(stat.S_IMODE(key.stat().st_mode),0o600)
                        self.assertEqual(stat.S_IMODE(folder.stat().st_mode),0o700)
                    raise RuntimeError("fixture failure")
            self.assertEqual(list(runner.iterdir()),[])

    def test_cleanup_only_owned_subtree(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner=Path(tmp)
            env={"GITHUB_ACTIONS":"true","RUNNER_TEMP":str(runner)}
            sentinel=runner/"unrelated"; sentinel.write_text("keep")
            root=S.private_root(env,create=True)
            S.write_private(root/"leftover",b"fixture")
            S.cleanup_ci(env)
            self.assertFalse(root.exists())
            self.assertEqual(sentinel.read_text(),"keep")
            S.cleanup_ci(env)

    def test_reject_missing_unsafe_runner(self):
        with self.assertRaises(ValueError):
            with S.private_temp({"GITHUB_ACTIONS":"true"}):
                self.fail("no CI fallback")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            env={"GITHUB_ACTIONS":"true","RUNNER_TEMP":str(root),"GITHUB_WORKSPACE":str(root)}
            with self.assertRaises(ValueError):
                S.runner_root(env)
            if os.name=="posix":
                target=root/"elsewhere";target.mkdir()
                (root/S.PRIVATE_ROOT).symlink_to(target,target_is_directory=True)
                env.pop("GITHUB_WORKSPACE")
                with self.assertRaises(ValueError):
                    S.cleanup_ci(env)
                self.assertTrue(target.exists())

    def test_known_environment_guard_and_mask(self):
        env={"ANDROID_KEYSTORE_BASE64":"fixture","TRANSPORT_PRIVATE_KEY":"fixture",
             "ORG_GRADLE_PROJECT_signingPassword":"fixture","PATH":"safe"}
        self.assertEqual(S.clean_env(env),{"PATH":"safe"})
        with self.assertRaises(ValueError):
            S.guard_branch(env)
        with self.assertRaises(ValueError):
            S.guard_branch({"GH_TOKEN":"fixture"},scan=True)
        S.guard_branch({"PATH":"safe"},scan=True)
        output=io.StringIO()
        S.mask_ci("fiction%value\r\nnext",{"GITHUB_ACTIONS":"true"},output)
        self.assertEqual(output.getvalue(),"::add-mask::fiction%25value%0D%0Anext\n")
        output=io.StringIO()
        S.mask_ci("fixture",{},output)
        self.assertEqual(output.getvalue(),"")

    def signing_env(self,runner):
        return {"GITHUB_ACTIONS":"true","CI":"true","RUNNER_TEMP":str(runner),
                 "EXPECTED_CERT_SHA256":"a"*64,"ANDROID_KEYSTORE_BASE64":"Zml4dHVyZQ==",
                 "ANDROID_KEYSTORE_PASSWORD":"fixture-pass","ANDROID_KEY_ALIAS":"fixture-alias",
                 "ANDROID_KEY_PASSWORD":"fixture-key-pass","TRANSPORT_PRIVATE_KEY":"fixture-transport"}

    def test_apk_failed_signing_removes_real_fixture_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);runner=root/"runner";runner.mkdir()
            inp=root/"input";inp.mkdir()
            apk=inp/"app-release-unsigned.apk"
            with zipfile.ZipFile(apk,"w") as archive:
                archive.writestr("AndroidManifest.xml","fixture")
                archive.writestr("classes.dex","fixture")
            a=SimpleNamespace(input_dir=inp,output_dir=root/"dist",sdk=root/"sdk",application_id="org.example.fixture")
            def fake(*args,**kwargs):
                if args[1]=="sign":
                    key=Path(args[args.index("--ks")+1])
                    self.assertTrue(key.is_relative_to(runner))
                    self.assertEqual(key.read_bytes(),b"fixture")
                    self.assertNotIn("ANDROID_KEYSTORE_BASE64",kwargs["env"])
                    self.assertNotIn("TRANSPORT_PRIVATE_KEY",kwargs["env"])
                    self.assertTrue(kwargs["quiet"])
                    raise subprocess.CalledProcessError(1,["fixture"])
                self.assertFalse(any(S.known_signing_name(k) for k in kwargs["env"]))
            with patch.dict(os.environ,self.signing_env(runner),clear=True),patch.object(A,"run",side_effect=fake):
                with self.assertRaises(subprocess.CalledProcessError):
                    A.release(a)
            self.assertEqual(list(runner.iterdir()),[])
            self.assertFalse(a.output_dir.exists())

    def test_aab_failed_signing_removes_fixture_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);runner=root/"runner";runner.mkdir()
            project=create_project.generate(root/"app","Fixture","org.example.fixture")
            spec=importlib.util.spec_from_file_location("security_builder",project/"build_android.py")
            builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
            bundle=project/"app/build/outputs/bundle/release"
            bundle.mkdir(parents=True)
            (bundle/"app-release.aab").write_bytes(b"fixture")
            def fail(args,**kwargs):
                key=Path(args[args.index("-keystore")+1])
                self.assertTrue(key.is_relative_to(runner))
                self.assertEqual(key.read_bytes(),b"fixture")
                self.assertNotIn("ANDROID_KEYSTORE_BASE64",kwargs["env"])
                self.assertNotIn("TRANSPORT_PRIVATE_KEY",kwargs["env"])
                raise subprocess.CalledProcessError(1,["fixture"])
            with patch.dict(os.environ,self.signing_env(runner),clear=True),patch.object(builder.shutil,"which",return_value="/fixture/tool"),patch.object(builder,"run",side_effect=fail):
                with self.assertRaises(subprocess.CalledProcessError):
                    builder.package_selected("aab",root/"sdk",project/"dist")
            self.assertEqual(list(runner.iterdir()),[])
            self.assertFalse((project/"dist").exists())

    def test_cms_failed_decryption_removes_fixture_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner=Path(tmp)
            env={"GITHUB_ACTIONS":"true","CI":"true","RUNNER_TEMP":str(runner),
                 "TRANSPORT_PRIVATE_KEY":"-----BEGIN PRIVATE KEY-----\nfictionalPEMcomponent123\n-----END PRIVATE KEY-----"}
            def fail(source,cert,key,dest,expected):
                self.assertTrue(key.is_relative_to(runner))
                self.assertTrue(key.is_file())
                self.assertNotIn("TRANSPORT_PRIVATE_KEY",os.environ)
                raise ValueError("fixture")
            argv=["transfer.py","decrypt","fixture.cms","cert.pem","unsigned.apk","--sha256","a"*64]
            with patch.dict(os.environ,env,clear=True),patch.object(sys,"argv",argv),patch.object(T,"decrypt",side_effect=fail),patch("sys.stdout",new_callable=io.StringIO) as stdout,patch("sys.stderr",new_callable=io.StringIO):
                with self.assertRaises(SystemExit) as result:
                    T.main()
                self.assertEqual(result.exception.code,1)
                self.assertEqual(stdout.getvalue(),"::add-mask::fictionalPEMcomponent123\n")
            self.assertEqual(list(runner.iterdir()),[])
