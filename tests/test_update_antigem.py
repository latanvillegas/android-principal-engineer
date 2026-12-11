import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import installer
import skill_update as U
import export_antigem as A

class UpdateAndAntiGemTests(unittest.TestCase):
    def old_install(self, base):
        paths = installer.install_many('codex', base, ['android-resource-discovery','android-development'])
        current = json.loads((ROOT/'references/multi-skill-manifest.json').read_text())['target_version']
        for path in paths:
            p = path/'SKILL.md'
            p.write_text(p.read_text().replace(f'version: "{current}"','version: "7.0.0"'))
            m = path/'references/multi-skill-manifest.json'
            data = json.loads(m.read_text())
            data['target_version'] = '7.0.0'
            m.write_text(json.dumps(data))
            (path/'custom-notes.txt').write_text('local edits')
        return paths

    def test_update_preserves_backup_and_unrelated_skill(self):
        with tempfile.TemporaryDirectory() as d:
            paths = self.old_install(d)
            other = paths[0].parent/'unrelated'
            other.mkdir()
            (other/'SKILL.md').write_text('untouched')
            result = U.update('codex',d)
            self.assertEqual(result['status'],'UPDATED')
            self.assertEqual(set(result['updated']),{p.name for p in paths})
            for path in paths:
                self.assertEqual(U.read_identity(path,path.name),result['version'])
                self.assertEqual((Path(result['backup'])/'previous'/path.name/'custom-notes.txt').read_text(),'local edits')
            self.assertEqual((other/'SKILL.md').read_text(),'untouched')
            with self.assertRaises(ValueError):
                U.update('codex',d)

    def test_explicit_candidate_repair_preserves_backup(self):
        from toolchain_contract import verify
        with tempfile.TemporaryDirectory() as d:
            dest, = installer.install_many('codex', d, ['android-principal-engineer'])
            missing = dest/installer.TOOLCHAIN_WORKFLOWS[0]
            missing.unlink()
            (dest/'custom-notes.txt').write_text('keep me')
            with self.assertRaises(ValueError):
                U.update('codex', d)
            result = U.update('codex', d, repair_candidate=True)
            self.assertEqual(result['status'], 'UPDATED')
            self.assertEqual(verify(dest), verify(ROOT))
            for name in ('LICENSE','NOTICE'):
                self.assertEqual((dest/name).read_bytes(), (ROOT/name).read_bytes())
            previous = Path(result['backup'])/'previous'/dest.name
            self.assertEqual((previous/'custom-notes.txt').read_text(), 'keep me')
            self.assertFalse((previous/installer.TOOLCHAIN_WORKFLOWS[0]).exists())

    def test_update_rolls_back_mid_swap(self):
        with tempfile.TemporaryDirectory() as d:
            paths = self.old_install(d)
            original = U.move_new
            def fail_once(source,target):
                if source.parent.name == 'staged' and target.name == 'android-resource-discovery':
                    raise OSError('injected swap failure')
                return original(source,target)
            with patch.object(U,'move_new',side_effect=fail_once), self.assertRaises(OSError):
                U.update('codex',d)
            for path in paths:
                self.assertEqual(U.read_identity(path,path.name),'7.0.0')
                self.assertEqual((path/'custom-notes.txt').read_text(),'local edits')
            journal = next((Path(d)/'.ape-backups').glob('*/update.json'))
            self.assertEqual(json.loads(journal.read_text())['status'],'ROLLED_BACK')

    def test_update_refuses_unrecognized_or_symlink(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            parent=Path(d)/'.agents/skills'
            parent.mkdir(parents=True)
            (parent/'android-development').symlink_to(other,target_is_directory=True)
            with self.assertRaises(ValueError):
                U.update('codex',d)
            self.assertEqual(list(Path(other).iterdir()),[])

    def test_native_archive_is_skills_only_and_verified(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'antigem.zip'
            r=A.export(output)
            self.assertEqual(r['skills'],13)
            with zipfile.ZipFile(output) as z:
                m=json.loads(z.read('manifest.json'))
                self.assertEqual(m['manifest_version'],3)
                self.assertNotIn('background',m)
                self.assertNotIn('permissions',m)
                self.assertNotIn('mcp_tools',m)
                for name in ('LICENSE','NOTICE'):
                    self.assertEqual(z.read(name), (ROOT/name).read_bytes())
                self.assertEqual(len([n for n in z.namelist() if n.startswith('skills/') and n.count('/')==1]),13)
                self.assertIn('skills/android-resource-discovery/policies/multi-skill-contract.md',z.namelist())
                policy = 'policies/independent-review.md'
                for module in (ROOT/'skills').iterdir():
                    if not (module/'SKILL.md').is_file():
                        continue
                    prefix = f'skills/{module.name}/'
                    self.assertEqual(z.read(prefix+policy), (ROOT/policy).read_bytes())
                    self.assertIn(b'independent-review.md',
                                  z.read(prefix+'policies/multi-skill-contract.md'))
                self.assertIn(b'get_skill_file',z.read('skills/android-resource-discovery.md'))
                self.assertIsNone(z.testzip())
            with self.assertRaises(FileExistsError):
                A.export(output)
