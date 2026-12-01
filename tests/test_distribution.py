import importlib.util
import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'scripts/store_ready.py'
spec=importlib.util.spec_from_file_location('store_ready',P)
M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)

class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.apk=self.root/'app-release.apk'; self.apk.write_bytes(b'fixture only')
        self.evidence={'application_id':'com.example.app','version_code':2,'version_name':'2.0','sha256':hashlib.sha256(self.apk.read_bytes()).hexdigest(),'size_bytes':self.apk.stat().st_size,'certificate_sha256':'ab'*32,'commit':'a'*40,'run_url':'https://github.com/owner/repo/actions/runs/123'}
        self.listing={'application_id':'com.example.app','name':'Example','summary':'An example utility','description':'A utility that performs a specified function.','release_notes':'Fixed an issue.','website':'https://github.com/owner/repo','privacy_policy':'https://example.org/privacy','support':'help@example.org','distribution_rights_reviewed':True,'privacy_reviewed':True,'content_rating_reviewed':True,'device_test_reviewed':True,'developer_verification_reviewed':True,'previous_release':{'version_code':1,'certificate_sha256':'ab'*32,'application_id':'com.example.app'},'icon':'icon.png','screenshots':['screen.png']}
        for name in ('icon.png','screen.png'):
            Image.new('RGB',(512,512),'white').save(self.root/name)
    def check(self): return M.validate(self.listing,self.evidence,self.apk,self.root)
    def test_valid(self): self.assertEqual(self.check()['status'],'LOCAL_PREFLIGHT_PASSED')
    def test_changed_apk(self): self.apk.write_bytes(b'changed'); self.assertRaises(ValueError,self.check)
    def test_wrong_signer(self): self.listing['previous_release']['certificate_sha256']='cd'*32; self.assertRaises(ValueError,self.check)
    def test_version_not_increased(self): self.listing['previous_release']['version_code']=2; self.assertRaises(ValueError,self.check)
    def test_wrong_package(self): self.listing['application_id']='other.app'; self.assertRaises(ValueError,self.check)
    def test_missing_review(self): self.listing['privacy_reviewed']=False; self.assertRaises(ValueError,self.check)
    def test_missing_assets(self): self.listing['screenshots']=[]; self.assertRaises(ValueError,self.check)
    def test_asset_traversal(self): self.listing['icon']='../icon.png'; self.assertRaises(ValueError,self.check)
    def test_bad_evidence(self): self.evidence['run_url']='https://example.org/run'; self.assertRaises(ValueError,self.check)
    def test_new_app(self): self.listing['previous_release']=None; self.assertEqual(self.check()['status'],'LOCAL_PREFLIGHT_PASSED')
    def test_missing_history(self): del self.listing['previous_release']; self.assertRaises(ValueError,self.check)
    def test_bad_image(self): (self.root/'icon.png').write_bytes(b'not PNG'); self.assertRaises(ValueError,self.check)
    def test_workflow_economy(self):
        w=(ROOT/'templates/native-kotlin/.github/workflows/android-release.yml').read_text()
        self.assertIn('cache-disabled: false',w); self.assertIn('--build-cache',w); self.assertIn('compression-level: 0',w)
        self.assertIn('retention-days: 0',w); self.assertIn('retention-days: 1',w); self.assertNotIn('retention-days: 7',w); self.assertIn('if [[ ! -f',w)
