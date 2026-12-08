import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import export_chatgpt as E

class ChatGPTExportTests(unittest.TestCase):
    def test_one_skill_complete_core_and_deterministic_zip(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d)/'a.zip',Path(d)/'b.zip'
            result = E.export(a)
            second = E.export(b)
            self.assertEqual(result['registered_skills'],1)
            self.assertEqual(result['specialist_guides'],13)
            self.assertEqual(result['profiles'],25)
            self.assertEqual(result['sha256'],hashlib.sha256(a.read_bytes()).hexdigest())
            self.assertEqual(result['sha256'],second['sha256'])
            with zipfile.ZipFile(a) as z:
                names=z.namelist()
                prefix=E.NAME+'/'
                self.assertTrue(all(n.startswith(prefix) for n in names))
                self.assertEqual([n for n in names if Path(n).name.lower()=='skill.md'],[prefix+'SKILL.md'])
                self.assertEqual(len([n for n in names if n.startswith(prefix+'references/specialist-guides/') and n.endswith('.md')]),13)
                self.assertEqual(len([n for n in names if n.startswith(prefix+'agents/') and n.endswith('.md')]),25)
                self.assertIn(prefix+'policies/multi-skill-contract.md',names)
                self.assertIn(prefix+'scripts/skill_engine.py',names)
                for name in ('LICENSE','NOTICE'):
                    self.assertEqual(z.read(prefix+name), (ROOT/name).read_bytes())
                self.assertIn(b'ChatGPT hosted runtime',z.read(prefix+'SKILL.md'))
                self.assertIsNone(z.testzip())
            with self.assertRaises(FileExistsError):
                E.export(a)
            self.assertEqual(result['sha256'],hashlib.sha256(a.read_bytes()).hexdigest())

    def test_refuse_invalid_output(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                E.export(Path(d)/'not-zip.txt')
            with self.assertRaises(ValueError):
                E.export(ROOT/'not-created.zip')
