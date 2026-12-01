import hashlib, importlib.util, os, shutil, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import controller as C
import installer as I
SHA='a'*40; CERT='b'*64
p=ROOT/'templates/native-kotlin/.github/release-tools/transfer.py'
spec=importlib.util.spec_from_file_location('transfer',p); T=importlib.util.module_from_spec(spec); spec.loader.exec_module(T)

def api_for(runs=(),jobs=()):
    def api(path):
        if '/commits/' in path: return {'sha':SHA}
        if '/attempts/' in path: return {'total_count':len(jobs),'jobs':list(jobs)}
        if '/actions/workflows/' in path: return {'total_count':len(runs),'workflow_runs':list(runs)}
        return {'default_branch':'main'}
    return api

def run(status='completed',conclusion='failure'):
    return {'id':7,'head_sha':SHA,'event':'workflow_dispatch','path':C.engine.WORKFLOW,'head_repository':{'full_name':'o/r'},'status':status,'conclusion':conclusion}
class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup); self.root=Path(self.temp.name); self.db=C.open_db(self.root/'state.db'); self.addCleanup(self.db.close)
    def test_state_persists(self):
        C.new_task(self.db,'one','CREATE','o/r',SHA); C.advance(self.db,'one','NEW','PLANNED',CERT)
        from contextlib import closing
        with closing(C.open_db(self.root/'state.db')) as db: self.assertEqual(C.status(db,'one')['state'],'PLANNED')
        self.assertIn('product-engineer',C.status(self.db,'one')['profiles'])
    def test_illegal_transition(self):
        C.new_task(self.db,'one','CREATE','o/r',SHA)
        with self.assertRaises(ValueError): C.advance(self.db,'one','NEW','VERIFIED',CERT)
    def test_stale_transition(self):
        C.new_task(self.db,'one','CREATE','o/r',SHA); C.advance(self.db,'one','NEW','PLANNED',CERT)
        with self.assertRaises(ValueError): C.advance(self.db,'one','NEW','BLOCKED',CERT)
    def test_budget(self): self.assertEqual(C.remote_plan('o/r',SHA,57,api_for())['decision'],'STOP_BUDGET')
    def test_candidate(self): self.assertEqual(C.remote_plan('o/r',SHA,58,api_for())['decision'],'DISPATCH_CANDIDATE')
    def test_active_other_commit(self): self.assertEqual(C.remote_plan('o/r',SHA,58,api_for([dict(run('queued'),head_sha='c'*40)]))['decision'],'WAIT')
    def test_success_blocks(self): self.assertEqual(C.remote_plan('o/r',SHA,58,api_for([run(conclusion='success')]))['decision'],'VERIFY_EXISTING')
    def test_minutes_rounding(self):
        jobs=[{'status':'completed','conclusion':'success','started_at':'2026-01-01T00:00:00Z','completed_at':'2026-01-01T00:01:01Z'}]
        self.assertEqual(C.job_minutes(jobs),2); self.assertEqual(C.remote_plan('o/r',SHA,59,api_for([run()],jobs))['decision'],'STOP_BUDGET')
    def test_requires_authorization(self):
        with self.assertRaises(ValueError): C.dispatch(self.db,'o/r',SHA,58,False,api_for(),lambda: self.fail())
    def test_duplicate_dispatch(self):
        sent=[]; C.dispatch(self.db,'o/r',SHA,58,True,api_for(),lambda: sent.append(1))
        with self.assertRaises(sqlite3.IntegrityError): C.dispatch(self.db,'o/r',SHA,58,True,api_for(),lambda: sent.append(2))
        self.assertEqual(sent,[1])
    def test_unknown_dispatch_retained(self):
        def fail(): raise OSError('unknown')
        with self.assertRaises(OSError): C.dispatch(self.db,'o/r',SHA,58,True,api_for(),fail)
        self.assertEqual(self.db.execute('SELECT status FROM dispatches').fetchone()[0],'PENDING_OR_UNKNOWN')
    def test_quality_joins_checks(self):
        with patch.object(C.engine,'verify_existing',return_value={'sha256':CERT,'size_bytes':8}),patch.object(C.engine,'verify_remote',return_value={'size_bytes':9}):
            with self.assertRaises(ValueError): C.quality('o/r',SHA,1,Path('apk'),Path('sdk'),'a.b',CERT)
    def test_install_refuses_overwrite(self):
        dest=I.install('copilot',self.root); self.assertTrue((dest/'SKILL.md').is_file())
        with self.assertRaises(ValueError): I.install('copilot',self.root)
    @unittest.skipUnless(shutil.which('openssl') and shutil.which('git'),'OpenSSL and Git required')
    def test_preflight_real_checkout(self):
        root=self.root/'repo'; root.mkdir(); tools=root/'.github/release-tools'; tools.mkdir(parents=True); w=root/C.engine.WORKFLOW; w.parent.mkdir(); shutil.copyfile(ROOT/'templates/native-kotlin'/C.engine.WORKFLOW,w)
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(self.root/'key'),'-out',str(tools/'transport-cert.pem'),'-subj','/CN=Fixture','-days','1'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def git(*args): return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.DEVNULL).decode().strip()
        git('init'); git('config','user.name','Test'); git('config','user.email','test@example.org'); git('add','.'); git('commit','-m','reviewed'); sha=git('rev-parse','HEAD')
        self.assertEqual(C.preflight(root,sha)['status'],'STATIC_PREFLIGHT_PASSED')
        (root/'untracked').write_text('change')
        with self.assertRaises(ValueError): C.preflight(root,sha)
    def test_workflow_isolation(self):
        import yaml
        w=yaml.load((ROOT/'templates/native-kotlin/.github/workflows/android-release.yml').read_text(),Loader=yaml.BaseLoader)
        self.assertEqual(set(w['jobs']),{'build','sign','cleanup'}); self.assertNotIn('environment',w['jobs']['build']); self.assertEqual(w['jobs']['sign']['needs'],'build')
        self.assertNotIn('secrets.',str(w['jobs']['build'])); self.assertNotIn('assembleRelease',str(w['jobs']['sign']))
        self.assertIn('release-transfer.cms',str(w['jobs']['build'])); self.assertIn('releaseDependencyInventory',str(w['jobs']['build']))
@unittest.skipUnless(shutil.which('openssl'),'OpenSSL required')
class TransferTests(unittest.TestCase):
    def test_roundtrip_and_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); key=p/'key'; cert=p/'cert'; src=p/'input'; src.write_bytes(b'not an APK: transfer fixture')
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-subj','/CN=Fixture','-days','1'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            cipher=p/'cipher'; sha=T.encrypt(src,cert,cipher); self.assertNotIn(src.read_bytes(),cipher.read_bytes()); T.decrypt(cipher,cert,key,p/'output',sha); self.assertEqual((p/'output').read_bytes(),src.read_bytes())
            with self.assertRaises(ValueError): T.decrypt(cipher,cert,key,p/'wrong','0'*64)
            b=bytearray(cipher.read_bytes()); b[-1]^=1; cipher.write_bytes(b)
            with self.assertRaises((subprocess.CalledProcessError,ValueError)): T.decrypt(cipher,cert,key,p/'tampered',sha)
            self.assertFalse((p/'tampered').exists())
    def test_portable_cli_roundtrip(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); key=p/'key'; cert=p/'cert'; src=p/'input'; src.write_bytes(b'portable transfer fixture')
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-subj','/CN=Portable','-days','1'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            env={k:v for k,v in os.environ.items() if k not in ('CI','GITHUB_ACTIONS','TRANSPORT_PRIVATE_KEY')}
            cmd=[sys.executable,str(Path(T.__file__))]
            cipher=p/'cipher'; out=p/'output'
            enc=cmd+['encrypt',str(src),str(cert),str(cipher)]
            self.assertNotEqual(subprocess.run(enc,env=env,capture_output=True).returncode,0)
            sha=subprocess.check_output(enc+['--portable'],env=env,text=True).strip()
            self.assertNotIn(src.read_bytes(),cipher.read_bytes())
            dec=cmd+['decrypt',str(cipher),str(cert),str(out),'--sha256',sha,'--portable']
            self.assertNotEqual(subprocess.run(dec,env=env,capture_output=True).returncode,0)
            subprocess.run(dec,env=dict(env,TRANSPORT_PRIVATE_KEY=key.read_text()),check=True,capture_output=True)
            self.assertEqual(out.read_bytes(),src.read_bytes())
if __name__=='__main__': unittest.main()
