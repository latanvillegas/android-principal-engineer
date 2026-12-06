import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from eval_sessions import capture_posix, collect, schedule
from eval_batch import run_batch

@unittest.skipUnless(os.name=="posix","POSIX process group and permissions")
class CaptureTests(unittest.TestCase):
    def adapter(self,folder,body):
        path=folder/"adapter"
        path.write_text("#!"+sys.executable+"\n"+body+"\n",encoding="utf-8")
        path.chmod(0o700)
        return path

    def test_live_cap_on_fictional_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            adapter=self.adapter(root,"import sys\nsys.stdin.read()\nsys.stdout.buffer.write(b'x'*1000000)\nsys.stdout.flush()")
            output=root/"trace"
            with output.open("wb") as out:
                code,reason=capture_posix(adapter,b"{}",tmp,out,3,max_bytes=4096)
            self.assertEqual(reason,"TRACE_LIMIT")
            self.assertEqual(output.stat().st_size,4096)

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            adapter=self.adapter(root,"import time\ntime.sleep(30)")
            with (root/"trace").open("wb") as out:
                code,reason=capture_posix(adapter,b"{}",tmp,out,1)
            self.assertEqual(reason,"TIMEOUT")

    def test_private_collection_not_a_model_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            adapter=self.adapter(root,"import sys\nsys.stdin.read()\nprint('synthetic capture fixture')")
            dest=root/"private";dest.mkdir(mode=0o700)
            req=schedule("a"*40,["temporal"],5)["requests"][0]
            result=collect(req,adapter,dest,3)
            self.assertEqual(result["status"],"TRACE_CAPTURED_UNGRADED")
            self.assertEqual(stat.S_IMODE((dest/result["trace"]["path"]).stat().st_mode),0o600)
            self.assertEqual(stat.S_IMODE((dest/(req["id"]+".json")).stat().st_mode),0o600)
            with self.assertRaises(ValueError):collect(req,adapter,dest,3)

    def test_bounded_batch_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            adapter=self.adapter(root,"import sys,json\nr=json.load(sys.stdin)\nprint('synthetic fixture '+r['id'])")
            digest=hashlib.sha256(adapter.read_bytes()).hexdigest()
            dest=root/"private";dest.mkdir(mode=0o700)
            first=run_batch("a"*40,"codex","candidate",adapter,digest,dest,1,3,15)
            self.assertEqual(first["new_ungraded_captures"],1)
            second=run_batch("a"*40,"codex","candidate",adapter,digest,dest,1,3,15)
            self.assertEqual(second["existing_ungraded_captures"],1)
            self.assertEqual(second["new_ungraded_captures"],1)
            self.assertNotEqual(first["results"][0]["id"],second["results"][0]["id"])
            bad=run_batch("a"*40,"codex","candidate",adapter,"b"*64,dest,1,3,15)
            self.assertEqual(bad["stop_reason"],"ADAPTER_CHANGED")
            self.assertEqual(bad["new_capture_attempts"],0)
