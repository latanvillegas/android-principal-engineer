import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import create_project

class BuildIntelligenceTests(unittest.TestCase):
    def test_generated_workflows(self):
        with tempfile.TemporaryDirectory() as tmp:
            for ui in ("native","compose"):
                project=create_project.generate(Path(tmp)/ui,"Diagnostic Test","org.example.diagnostic",ui)
                folder=project/".github/workflows"
                branch=yaml.safe_load((folder/"android-branch-test.yml").read_text())
                inputs=branch[True]["workflow_dispatch"]["inputs"]
                self.assertEqual(inputs["format"]["default"],"release")
                self.assertIs(inputs["publish_build_scan"]["default"],False)
                setup=next(s for s in branch["jobs"]["build"]["steps"] if s.get("uses","").startswith("gradle/actions/setup-gradle"))
                self.assertIs(inputs["disable_build_scan"]["default"],False)
                self.assertEqual(setup["with"]["build-scan-publish"],"${{ inputs.publish_build_scan && !inputs.disable_build_scan }}")
                self.assertIn("!inputs.disable_build_scan) && 'yes'",setup["with"]["build-scan-terms-of-use-agree"])
                self.assertIs(inputs["profile_build"]["default"],False)
                self.assertEqual(sum(s.get("uses","").startswith("actions/upload-artifact") for s in branch["jobs"]["build"]["steps"]),1)
                for name in ("android-build.yml","android-release.yml"):
                    src=(folder/name).read_text()
                    self.assertNotIn("publish_build_scan",src)
                    self.assertIn("build-scan-publish: false",src)
                self.assertIn("--no-scan",(project/"build_android.py").read_text())
                self.assertIn("--no-scan",(folder/"android-release.yml").read_text())

    @unittest.skipUnless(shutil.which("bash"),"Bash required")
    def test_branch_arguments_without_real_build(self):
        # Test double checks command routing only, never treated as actual APK evidence.
        with tempfile.TemporaryDirectory() as tmp:
            project=Path(tmp)
            script=ROOT/"templates/native-kotlin/build_branch_apk.sh"
            fake=project/"gradle"
            fake.write_text("#!/bin/bash\nprintf '%s\\n' \"$@\" > args.txt\nmkdir -p app/build/outputs/apk/release\nprintf fixture > app/build/outputs/apk/release/app-release.apk\n")
            fake.chmod(0o700)
            env=dict(os.environ,PATH=str(project)+os.pathsep+os.environ["PATH"])
            env.pop("GITHUB_ACTIONS",None);env.pop("APE_SCAN_AUTHORIZED",None)
            env={k:v for k,v in env.items() if k not in ("GH_TOKEN","GITHUB_TOKEN","NPM_TOKEN","NODE_AUTH_TOKEN","MAVEN_PASSWORD","AWS_SECRET_ACCESS_KEY","AWS_SESSION_TOKEN","AZURE_CLIENT_SECRET","GOOGLE_APPLICATION_CREDENTIALS","DEVELOCITY_ACCESS_KEY") and not k.startswith(("ANDROID_KEYSTORE","ANDROID_KEY_","ANDROID_SIGNING","ORG_GRADLE_PROJECT_","TRANSPORT_PRIVATE_KEY","ANDROID_TRANSPORT_PRIVATE_KEY","EXPECTED_CERT_SHA256","APE_NEW_KEY_PASSWORD","KEYSTORE_","KEY_PASSWORD"))}
            def run(*args, e=env):
                return subprocess.run(["bash",str(script),"release",*args],cwd=project,env=e,capture_output=True,text=True)
            self.assertEqual(run().returncode,0)
            self.assertIn("--no-scan",(project/"args.txt").read_text().splitlines())
            self.assertNotIn("--profile",(project/"args.txt").read_text().splitlines())
            self.assertEqual(run("--no-profile").returncode,0)
            self.assertNotIn("--profile",(project/"args.txt").read_text().splitlines())
            self.assertEqual(run("--profile").returncode,0)
            self.assertIn("--profile",(project/"args.txt").read_text().splitlines())
            self.assertNotEqual(run("--scan").returncode,0)
            self.assertNotEqual(run("--bogus").returncode,0)
            self.assertNotEqual(run("--scan",e=dict(env,GITHUB_ACTIONS="true")).returncode,0)
            self.assertEqual(run("--scan",e=dict(env,GITHUB_ACTIONS="true",APE_SCAN_AUTHORIZED="true")).returncode,0)
            self.assertIn("--scan",(project/"args.txt").read_text().splitlines())
            self.assertNotIn("--no-scan",(project/"args.txt").read_text().splitlines())
            self.assertNotEqual(run("--scan",e=dict(env,GITHUB_ACTIONS="true",APE_SCAN_AUTHORIZED="true",ANDROID_KEYSTORE_BASE64="fixture")).returncode,0)
            self.assertNotEqual(run(e=dict(env,TRANSPORT_PRIVATE_KEY="fixture")).returncode,0)
