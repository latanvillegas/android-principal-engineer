"""Synthetic, offline trust-boundary regressions. No provider or device access."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import engine, eval_sessions, performance
from engines import ci_economy, skill_lifecycle


class TrustBoundaryTests(unittest.TestCase):
    def test_git_inherited_context_cannot_redirect_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            repos=[]
            for name in ('first','second'):
                root=Path(tmp)/name
                subprocess.run(['git','init','-q',str(root)],check=True)
                subprocess.run(['git','-C',str(root),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-q','--allow-empty','-m',name],check=True)
                sha=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()
                repos.append((root,sha))
            root,sha=repos[0]
            with patch.dict(os.environ,{'GIT_DIR':str(repos[1][0]/'.git'),'GIT_WORK_TREE':str(repos[1][0])}):
                self.assertEqual(engine.git(root,'rev-parse','HEAD'),sha)
                self.assertEqual(ci_economy.git(root,'rev-parse','HEAD').decode().strip(),sha)
                self.assertEqual(skill_lifecycle.git(root,'rev-parse','HEAD').decode().strip(),sha)

    def test_adb_option_like_serial_rejected_before_execution(self):
        with patch.object(performance.subprocess,'run') as run:
            with self.assertRaises(ValueError):
                performance.sample('-invalid','org.example.app')
            run.assert_not_called()

    def test_non_posix_collection_rejected_before_execution(self):
        root=Path('/unused')
        with patch.object(eval_sessions.os,'name','nt'), patch.object(eval_sessions.subprocess,'Popen') as spawn:
            with self.assertRaisesRegex(ValueError,'requires POSIX'):
                eval_sessions.collect({},root,root,1)
            spawn.assert_not_called()

    @unittest.skipUnless(os.name=='posix','POSIX adapter permissions')
    def test_adapter_permissions_digest_and_input_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); adapter=root/'adapter'
            adapter.write_text('#!'+sys.executable+'\nimport sys\nsys.stdin.read()\nprint("fixture")\n')
            adapter.chmod(0o700)
            request=eval_sessions.schedule('a'*40,['temporal'],5)['requests'][0]
            expected=hashlib.sha256(adapter.read_bytes()).hexdigest()
            with patch.object(eval_sessions.subprocess,'Popen') as spawn:
                with self.assertRaisesRegex(ValueError,'pipe budget'):
                    eval_sessions.capture_posix(adapter,b'x'*4097,tmp,io.BytesIO(),1)
                with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):
                    eval_sessions.collect(request,adapter,root,1,expected_adapter_sha='b'*64)
                adapter.chmod(0o722)
                with self.assertRaisesRegex(ValueError,'group/world writable'):
                    eval_sessions.collect(request,adapter,root,1)
                spawn.assert_not_called()
            adapter.chmod(0o700)
            result=eval_sessions.collect(request,adapter,root,3,expected_adapter_sha=expected)
            self.assertEqual(result['status'],'TRACE_CAPTURED_UNGRADED')
            self.assertEqual(result['adapter_sha256'],expected)

    @unittest.skipUnless(os.name=='posix','POSIX adapter capture')
    def test_changed_adapter_blocks_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); adapter=root/'adapter'
            adapter.write_text('#!'+sys.executable+'\nimport sys\nfrom pathlib import Path\nsys.stdin.read()\np=Path(__file__)\np.write_text(p.read_text()+"\\n# changed\\n")\nprint("fixture")\n')
            adapter.chmod(0o700)
            request=eval_sessions.schedule('a'*40,['temporal'],5)['requests'][0]
            result=eval_sessions.collect(request,adapter,root,3)
            self.assertEqual(result['status'],'BLOCKED')
            self.assertEqual(result['capture_failure'],'ADAPTER_CHANGED')
