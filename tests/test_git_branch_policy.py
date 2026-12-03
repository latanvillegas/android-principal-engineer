import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import create_project
import installer

class DevFirstPolicyTests(unittest.TestCase):
    def test_shared_and_legacy_contract(self):
        policy = (ROOT / 'policies/git-branch-policy.md').read_text().lower()
        for phrase in ('sole default working branch', 'exact current reviewed main commit',
                       'never create another branch', 'enable auto-merge',
                       'permission to open a pr is not permission to merge it',
                       'do not create main merely to satisfy tooling'):
            self.assertIn(phrase, policy)
        for rel in ('SKILL.md', 'AGENTS.md', 'policies/multi-skill-contract.md',
                    'policies/release-contract.md'):
            text = (ROOT / rel).read_text()
            self.assertIn('DEV_FIRST', text)
            self.assertIn('git-branch-policy.md', text)
            self.assertIn('never automatically open a promotion PR', text)

    def test_installed_and_generated_policy(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            dest = installer.install_many('portable', base, ['android-principal-engineer'])[0]
            self.assertEqual((dest/'policies/git-branch-policy.md').read_bytes(),
                             (ROOT/'policies/git-branch-policy.md').read_bytes())
            self.assertIn('git-branch-policy.md', (dest/'AGENTS.md').read_text())
            for ui in ('native', 'compose'):
                app = create_project.generate(base/ui, 'Dev First', 'org.example.devfirst', ui)
                instructions = (app/'AGENTS.md').read_text()
                self.assertIn('sole default working branch', instructions)
                self.assertIn('Never automatically open a promotion PR', instructions)
                for name in ('android-build.yml', 'android-release.yml'):
                    self.assertIn("github.ref == 'refs/heads/main' &&",
                                  (app/'.github/workflows'/name).read_text())
                workflow=(app/'.github/workflows/android-branch-test.yml').read_text()
                self.assertIn("github.ref_name != 'main'", workflow)
                self.assertIn("github.ref_name == 'dev'", workflow)
