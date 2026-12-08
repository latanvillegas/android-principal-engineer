"""Offline regression of output and archive limits; no external services."""
import hashlib
import io
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import engine
from engines import bounded_capture as cap, external_discovery as discovery


class BoundedCaptureTests(unittest.TestCase):
    @unittest.skipUnless(os.name=='posix','POSIX transport')
    def test_limit_during_capture_and_stderr_discard(self):
        with io.BytesIO() as output:
            with self.assertRaisesRegex(ValueError,'byte budget'):
                cap.capture_to([sys.executable,'-c','import os; os.write(1,b"x"*65536)'],output,max_bytes=128,timeout=3)
            self.assertLessEqual(output.tell(),128)
        self.assertEqual(cap.capture_bytes([sys.executable,'-c','import os; os.write(2,b"x"*200000); os.write(1,b"ok")'],max_bytes=2,timeout=3),b'ok')

    @unittest.skipUnless(os.name=='posix','POSIX transport')
    def test_timeout_and_nonzero(self):
        with self.assertRaisesRegex(ValueError,'timed out'):
            cap.capture_bytes([sys.executable,'-c','import time; time.sleep(20)'],max_bytes=8,timeout=0.15)
        with self.assertRaisesRegex(ValueError,'failed'):
            cap.capture_bytes([sys.executable,'-c','raise SystemExit(3)'],max_bytes=8,timeout=3)

    def test_non_posix_rejected_before_execution(self):
        with patch.object(cap.os,'name','nt'), patch.object(cap.subprocess,'Popen') as spawn:
            with self.assertRaisesRegex(ValueError,'requires POSIX'):
                cap.capture_bytes(['fixture'],max_bytes=8,timeout=1)
            spawn.assert_not_called()

    @unittest.skipUnless(os.name=='posix','POSIX transport')
    def test_discovery_and_gh_real_transport_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake=Path(tmp)/'gh'
            fake.write_text('#!'+sys.executable+'\nimport os\nos.write(1,b"x"*65536)\n')
            fake.chmod(0o700)
            with patch.object(discovery.shutil,'which',return_value=str(fake)), patch.object(discovery.original,'MAX_BYTES',128):
                with self.assertRaisesRegex(ValueError,'byte budget'):
                    discovery._run('gh',[],dict(os.environ))
            with patch.object(engine.shutil,'which',return_value=str(fake)), patch.object(engine,'MAX_JSON',128):
                with self.assertRaisesRegex(ValueError,'byte budget'):
                    engine.gh_api('repos/o/r/actions/runs/1')
                with io.BytesIO() as out:
                    with self.assertRaisesRegex(ValueError,'byte budget'):
                        engine.gh_api('repos/o/r/actions/artifacts/1/zip',binary=True,output=out,max_bytes=128)
                    self.assertLessEqual(out.tell(),128)

    def test_archive_metadata_preflight(self):
        with io.BytesIO() as out:
            with zipfile.ZipFile(out,'w') as z:
                z.writestr('app-release.apk',b'abc')
            data=out.getvalue()
        self.assertEqual(engine.artifact_hash(io.BytesIO(data))['sha256'],hashlib.sha256(b'abc').hexdigest())
        corrupt=bytearray(data)
        eocd=data.rfind(b'PK\x05\x06')
        struct.pack_into('<I',corrupt,eocd+12,0x40000000)
        with patch.object(engine.zipfile,'ZipFile') as parser:
            with self.assertRaisesRegex(ValueError,'ZIP directory'):
                engine.artifact_hash(bytes(corrupt))
            parser.assert_not_called()

    def test_archive_rejects_unbounded_compression_before_open(self):
        for method in (zipfile.ZIP_BZIP2,zipfile.ZIP_LZMA):
            with self.subTest(method=method), io.BytesIO() as out:
                with zipfile.ZipFile(out,'w',compression=method) as z:
                    z.writestr('app-release.apk',b'x'*1024)
                with patch.object(zipfile.ZipFile,'open') as entry:
                    with self.assertRaisesRegex(ValueError,'Unsupported or encrypted'):
                        engine.artifact_hash(out.getvalue())
                    entry.assert_not_called()

    def test_pagination_checks_all_pages_without_retaining_raw_payloads(self):
        base={'head_sha':'a'*40,'event':'workflow_dispatch','path':engine.WORKFLOW,'head_repository':{'full_name':'o/r'},'status':'completed','conclusion':'success'}
        first={'total_count':101,'workflow_runs':[dict(base,id=i) for i in range(1,101)]}
        last={'total_count':101,'workflow_runs':[dict(base,id=101)]}
        with patch.object(engine,'gh_api',side_effect=[first,last]):
            self.assertEqual(engine.plan('o/r','a'*40)['successful_run_ids'],list(range(1,102)))
        last['workflow_runs'][0]['id']=100
        with patch.object(engine,'gh_api',side_effect=[first,last]), self.assertRaisesRegex(ValueError,'duplicate'):
            engine.plan('o/r','a'*40)
