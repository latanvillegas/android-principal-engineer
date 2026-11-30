import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('audit', ROOT/'scripts/audit.py')
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'repo'; self.root.mkdir()
        self.file = self.root/'AndroidManifest.xml'; self.file.write_text('<manifest/>\n')
    def ledger(self): return A.inventory(self.root)
    def record(self, **kw):
        d = dict(id='F-1', unit='manifest-ipc', verdict='confirmed', finder='agent-a', verifier='agent-b', severity='high', impact='Unauthorized disclosure', boundary='External app to private data', evidence=[{'path':'AndroidManifest.xml','start':1,'end':1}], observed='Fixture read protected data', unresolved='', rationale='Independent fixture review')
        d.update(kw); return d
    def test_inventory_manifest(self):
        d=self.ledger(); self.assertIn('AndroidManifest.xml',d['files']); self.assertEqual(d['units']['manifest-ipc']['paths'],['AndroidManifest.xml']); self.assertEqual(d['units']['manifest-ipc']['status'],'planned')
    def test_inventory_no_execution(self):
        (self.root/'build.gradle').write_text('throw new Exception("do not run")'); self.assertIn('build.gradle',self.ledger()['files'])
    def test_symlink_skipped(self):
        (self.root/'outside.kt').symlink_to(self.file); d=self.ledger(); self.assertNotIn('outside.kt',d['files']); self.assertIn('outside.kt',d['skipped'])
    def test_change_detection(self):
        before=self.ledger(); self.file.write_text('<manifest>changed</manifest>\n'); self.assertEqual(A.compare(before,self.ledger())['changed'],['AndroidManifest.xml'])
    def test_added_removed(self):
        before=self.ledger(); self.file.unlink(); (self.root/'new.kt').write_text('val x = 1\n'); d=A.compare(before,self.ledger()); self.assertEqual(d['removed'],['AndroidManifest.xml']); self.assertEqual(d['added'],['new.kt'])
    def test_confirmed_valid_shape(self): A.validate(self.ledger(),[self.record()])
    def test_same_verifier_rejected(self):
        with self.assertRaises(ValueError): A.validate(self.ledger(),[self.record(verifier='agent-a')])
    def test_pending_no_severity(self):
        r=self.record(verdict='needs_validation',severity=None,verifier=None,unresolved='Merged manifest unavailable',observed=''); A.validate(self.ledger(),[r]);
        with self.assertRaises(ValueError): A.validate(self.ledger(),[dict(r,severity='high')])
    def test_bad_line(self):
        with self.assertRaises(ValueError): A.validate(self.ledger(),[self.record(evidence=[{'path':'AndroidManifest.xml','start':1,'end':99}])])
    def test_wrong_unit(self):
        with self.assertRaises(ValueError): A.validate(self.ledger(),[self.record(unit='native')])
    def test_duplicate(self):
        with self.assertRaises(ValueError): A.validate(self.ledger(),[self.record(),self.record()])
    def test_stale_source(self):
        before=self.ledger(); self.file.write_text('changed');
        with self.assertRaises(ValueError): A.validate(before,[self.record()],self.ledger())
    def test_empty_coverage_not_complete(self):
        d=self.ledger(); self.assertFalse(A.coverage(d)['complete']); self.assertEqual(A.coverage(d)['reviewed'],0)
    def test_apk_static_only(self):
        p=self.root/'test.apk'
        with zipfile.ZipFile(p,'w') as z: z.writestr('AndroidManifest.xml',b'binary'); z.writestr('classes.dex',b'dex'); z.writestr('lib/arm64-v8a/libtest.so',b'elf')
        d=A.inspect_apk(p); self.assertEqual(d['native_abis'],['arm64-v8a']); self.assertEqual(d['signature'],'not_verified')
    def test_apk_traversal(self):
        p=self.root/'test.apk'
        with zipfile.ZipFile(p,'w') as z: z.writestr('../bad',b'x')
        with self.assertRaises(ValueError): A.inspect_apk(p)
    def test_report_outside_source(self):
        with self.assertRaises(ValueError): A.write_new(self.root/'report.json',{},self.root)
    def test_no_overwrite(self):
        p=Path(self.tmp.name)/'report.json'; A.write_new(p,{'test':1},self.root)
        with self.assertRaises(FileExistsError): A.write_new(p,{},self.root)
        self.assertEqual(json.loads(p.read_text()),{'test':1})

if __name__=='__main__': unittest.main()
