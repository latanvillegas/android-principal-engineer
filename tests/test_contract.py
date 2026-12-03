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
        self.assertLess(skill.index('## Autonomous task entry'),skill.index('## Workflow'))
        for profile in ('FAST','STANDARD','PRODUCTION','ENTERPRISE'):
            self.assertIn(profile,skill)
            self.assertIn(profile,policy)
        self.assertIn('Start immediately with profile PRODUCTION by default',skill)
        self.assertIn('PRODUCTION is the default profile',policy)
        self.assertIn('Do not silently downgrade',policy)
        self.assertIn('Profile selection does not grant',policy)
        self.assertIn('profile-selection.md',release)
        self.assertIn('app-release.apk',release)

    def test_build_environment_selection_contract(self):
        skill=(ROOT/'SKILL.md').read_text()
        policy=(ROOT/'policies/build-environment-selection.md').read_text()
        release=(ROOT/'policies/release-contract.md').read_text()
        for name in ('LOCAL','GITHUB ACTIONS','CI/CLOUD'):
            self.assertIn(name,skill)
            self.assertIn(name,policy)
        self.assertIn('A build environment is not a prerequisite',policy)
        self.assertIn('No remote environment is authorized by default',policy)
        self.assertIn('without a build environment selection',skill)
        self.assertIn('previously authorized',policy)
        self.assertIn('Never silently change an explicitly required host',policy)
        self.assertIn('ENTERPRISE does not implicitly select GitHub Actions',policy)
        self.assertIn('only for compilation or Gradle-based Android checks',release)
        self.assertIn('Debug, AAB and other formats require separate explicit per-task requests',policy)

    def test_enterprise_all_environments(self):
        policy=(ROOT/'policies/build-environment-selection.md').read_text()
        skill=(ROOT/'SKILL.md').read_text()
        portable=(ROOT/'references/enterprise-portable.md').read_text()
        self.assertIn('| ENTERPRISE | Allowed with isolated local',policy)
        self.assertIn('Allowed with equivalent isolated workers',policy)
        self.assertIn('ENTERPRISE supports all three environments',skill)
        self.assertNotIn('ENTERPRISE requires explicitly chosen GITHUB ACTIONS',skill)
        self.assertIn('separate trusted signer identity and isolated workspace',portable)
        self.assertIn('--portable',portable)
        self.assertIn('APE_RELEASE_INVENTORY',portable)
        self.assertIn('--local',portable)

    def test_no_emulator_provisioning_or_automatic_runtime(self):
        import re
        import yaml
        for relative in ('SKILL.md', 'AGENTS.md', 'policies/release-contract.md',
                         'policies/profile-selection.md', 'policies/build-environment-selection.md'):
            self.assertIn('Never build, package, download, install, configure, create, boot or launch an Android emulator',
                          (ROOT/relative).read_text())
        self.assertFalse((ROOT/'scripts/verify_release_runtime.py').exists())
        portable = ROOT/'.github/workflows/portable-runtime-validation.yml'
        workflow = yaml.safe_load(portable.read_text())
        self.assertEqual(set(workflow.get('on', workflow.get(True, {}))), {'workflow_dispatch'})
        paths = list((ROOT/'.github/workflows').glob('*.yml'))
        paths += list((ROOT/'templates').rglob('*.yml'))
        paths += [ROOT/'templates/native-kotlin/build_android.py',
                  ROOT/'scripts/verify_portable_release.sh']
        for path in paths:
            self.assertNotRegex(path.read_text(), r'(?i)system-images;|avdmanager|/dev/kvm|\bemulator\s+-|["\x27]emulator["\x27]|verify_release_runtime\.py', str(path))
