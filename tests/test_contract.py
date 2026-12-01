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

    def test_conversation_profile_selection_contract(self):
        skill=(ROOT/'SKILL.md').read_text()
        policy=(ROOT/'policies/profile-selection.md').read_text()
        release=(ROOT/'policies/release-contract.md').read_text()
        self.assertLess(skill.index('## Mandatory conversation entry gate'),skill.index('## Workflow'))
        for profile in ('FAST','STANDARD','PRODUCTION','ENTERPRISE'):
            self.assertIn(profile,skill)
            self.assertIn(profile,policy)
        for phrase in ('There is no default profile','Retain the selected profile for the entire current conversation','unless the initial request already explicitly selects one profile','Do not infer, automatically switch or ask again'):
            self.assertIn(phrase,skill)
        for phrase in ('starts UNSELECTED','wait for their reply','Do not ask again or silently switch','When the user explicitly requests another profile','If conversation context is unavailable','Profile selection does not grant','Debug, AAB and other formats require a separate explicit per-task request'):
            self.assertIn(phrase,policy)
        self.assertIn('profile-selection.md',release)
        self.assertNotIn('FAST (default)',skill)
        self.assertNotIn('FAST (default)',release)
        self.assertIn('app-release.apk',release)
