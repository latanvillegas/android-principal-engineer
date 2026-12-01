from pathlib import Path
import tempfile
import unittest
import yaml
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import create_project
class ArtifactLifecycleTests(unittest.TestCase):
    def test_generated_projects_inherit_single_final_artifact_policy(self):
        for ui in ('native','compose'):
            with tempfile.TemporaryDirectory() as tmp:
                p=create_project.generate(Path(tmp)/'app','Example','org.example.app',ui)
                folder=p/'.github/workflows'
                def load(name):
                    return yaml.load((folder/name).read_text(),Loader=yaml.BaseLoader)
                protected=load('android-release.yml')
                build,sign,cleanup=(protected['jobs'][x] for x in ('build','sign','cleanup'))
                self.assertEqual(cleanup['needs'],['build','sign'])
                self.assertEqual(cleanup['permissions'],{'contents':'read','actions':'write'})
                self.assertNotIn('environment',cleanup)
                self.assertNotIn('secrets.',str(cleanup))
                self.assertNotIn('gradle',str(cleanup).lower())
                self.assertNotIn('always()',str(cleanup))
                uploads=[s for s in sign['steps'] if 'upload-artifact@' in s.get('uses','')]
                self.assertEqual(len(uploads),1)
                self.assertEqual(uploads[0]['with']['retention-days'],'0')
                self.assertEqual(uploads[0]['with']['name'],'app-release-apk')
                self.assertEqual(uploads[0]['id'],'upload-final')
                self.assertEqual(sign['outputs']['final_artifact_id'],'${{ steps.upload-final.outputs.artifact-id }}')
                self.assertTrue((p/'.github/release-tools/finalize_artifacts.py').is_file())
                normal=load('android-build.yml')
                self.assertEqual(normal['on']['workflow_dispatch']['inputs']['format']['default'],'release')
                up=[s for s in normal['jobs']['build']['steps'] if 'upload-artifact@' in s.get('uses','')]
                self.assertEqual(len(up),1)
                self.assertEqual(up[0]['with']['retention-days'],'0')
                self.assertIn('dist/app-release.apk',up[0]['with']['path'])
                self.assertNotEqual(up[0]['with']['path'],'dist/')
