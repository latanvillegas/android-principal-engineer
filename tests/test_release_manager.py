import hashlib,io,sys,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'scripts'))
import engine as E,release_manager as R
SHA='a'*40; CERT='b'*64; HASH='c'*64
run={'head_sha':SHA,'event':'workflow_dispatch','path':E.WORKFLOW,'head_repository':{'full_name':'o/r'},'status':'completed','conclusion':'success'}

def stream_api(run, artifacts, archive):
    responses=iter((run,artifacts))
    def api(path, binary=False, **kwargs):
        if binary:
            return kwargs['output'].write(archive)
        return next(responses)
    return api

class ReleaseManagerTests(unittest.TestCase):
    def test_remote_encrypted_transfer(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('app-release.apk',b'fixture')
        archive=b.getvalue(); a={'name':E.ARTIFACT,'id':9,'expired':False,'size_in_bytes':len(archive),'digest':'sha256:'+hashlib.sha256(archive).hexdigest()}; rows=[{'name':'internal-encrypted-transfer','expired':True},a]
        with patch.object(E,'gh_api',side_effect=stream_api(run,{'total_count':2,'artifacts':rows},archive)):
            self.assertEqual(E.verify_remote('o/r',SHA,7,hashlib.sha256(b'fixture').hexdigest())['status'],'REMOTE_ARTIFACT_MATCHED')
        with patch.object(E,'gh_api',side_effect=[run,{'total_count':3,'artifacts':rows+[{'name':'unexpected'}]}]):
            with self.assertRaises(ValueError): E.verify_remote('o/r',SHA,7,hashlib.sha256(b'fixture').hexdigest())
    def test_upgrade(self):
        with patch.object(E,'verify_existing',side_effect=[{'version_code':1},{'version_code':2}]): self.assertEqual(R.upgrade('old','new','sdk','app',CERT)['status'],'UPGRADE_IDENTITY_PASSED')
        with patch.object(E,'verify_existing',side_effect=[{'version_code':2},{'version_code':2}]):
            with self.assertRaises(ValueError): R.upgrade('old','new','sdk','app',CERT)
    def test_stable(self):
        release={'tag_name':'v1','draft':False,'prerelease':False,'assets':[{'name':'app-release.apk','digest':'sha256:'+HASH,'size':4,'state':'uploaded'}]}
        def api(p): return run if '/actions/runs/' in p else release if '/releases/tags/' in p else {'sha':SHA}
        with patch.object(E,'verify_existing',return_value={'sha256':HASH,'size_bytes':4}):
            self.assertEqual(R.stable('o/r',SHA,1,'v1','apk','sdk','app',CERT,HASH,api)['status'],'STABLE_RELEASE_MATCHED')
            release['assets'][0]['digest']='sha256:'+CERT
            with self.assertRaises(ValueError): R.stable('o/r',SHA,1,'v1','apk','sdk','app',CERT,HASH,api)
