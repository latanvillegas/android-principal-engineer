from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class ContractTests(unittest.TestCase):
    def test_route_and_name(self):
        s=(ROOT/'SKILL.md').read_text(); self.assertIn('name: android-principal-engineer',s)
        for name in ('existing-apps','apk-review','engineering-loop','security-audit','performance'):
            self.assertIn('references/'+name+'.md',s); self.assertTrue((ROOT/'references'/f'{name}.md').is_file())
    def test_graph_guard_configured(self):
        base=ROOT/'templates/native-kotlin/.github'; w=(base/'workflows/android-release.yml').read_text()
        self.assertIn('--init-script .github/release-tools/release-only.init.gradle',w)
        s=(base/'release-tools/release-only.init.gradle').read_text(); self.assertIn('graph.allTasks',s); self.assertIn("contains('debug')",s)
    def test_sources(self):
        s=(ROOT/'SOURCES.md').read_text(); self.assertIn('github.com/mattpocock/skills',s); self.assertIn('github.com/cloudflare/security-audit-skill',s)
