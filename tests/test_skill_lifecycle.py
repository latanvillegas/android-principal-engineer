import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile
from engines import skill_lifecycle as skill

ROOT=Path(__file__).resolve().parents[1]
class SkillLifecycleTests(unittest.TestCase):
    def test_current_entrypoint_and_catalog(self):
        self.assertEqual(skill.validate(ROOT)['name'],'android-principal-engineer')
        r=skill.catalog_search(ROOT/'references/skill-catalog.json','diagram')
        self.assertGreaterEqual(len(r['matches']),3)
        self.assertEqual(len(json.loads((ROOT/'references/skill-catalog.json').read_text())),24)

    def test_invalid_metadata(self):
        with self.assertRaises(ValueError):
            skill.metadata('---\nname: test\nname: duplicate\ndescription: sample\n---\n')
        with self.assertRaises(ValueError):
            skill.metadata('---\nname: ../bad\ndescription: sample\n---\n')

    def test_package_reviewed_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'skill'; root.mkdir()
            (root/'SKILL.md').write_text('---\nname: test-skill\ndescription: test fixture\n---\n# Instructions\n')
            (root/'scripts').mkdir()
            (root/'scripts/example.py').write_text('print("fixture")\n')
            def git(*args):
                subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True)
            git('init'); git('config','user.email','fixture@example.invalid'); git('config','user.name','Fixture')
            git('add','.'); git('commit','-m','fixture')
            (root/'scripts/untracked.txt').write_text('not packaged')
            out=Path(d)/'test.skill'
            self.assertEqual(skill.package(root,out)['status'],'PACKAGED')
            with zipfile.ZipFile(out) as z:
                self.assertIn('SKILL.md',z.namelist())
                self.assertNotIn('scripts/untracked.txt',z.namelist())
            (root/'SKILL.md').write_text('dirty')
            with self.assertRaises(ValueError): skill.package(root,Path(d)/'dirty.skill')

    def test_mocked_online_discovery(self):
        raw=b'---\nname: test\ndescription: test\n---\n'
        sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw, usedforsecurity=False).hexdigest()
        def fetch(path):
            if '/git/trees/' in path:
                return {'sha':'a'*40,'tree':[{'path':'skills/test/SKILL.md','type':'blob','sha':sha}]}
            if '/git/blobs/' in path:
                return {'sha':sha,'encoding':'base64','size':len(raw),'content':base64.b64encode(raw).decode()}
            return {'default_branch':'main'}
        r=skill.discover('obra/superpowers','test',fetch)
        self.assertEqual(r['matches'][0]['blob_sha'],sha)
        self.assertEqual(skill.inspect('obra/superpowers',sha,fetch)['content'],raw.decode())
        with self.assertRaises(ValueError): skill.discover('evil/unknown','test',fetch)
