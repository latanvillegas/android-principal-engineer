import importlib.util, io, json, hashlib, tempfile, unittest, zipfile, subprocess, struct
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
E=load('engine', ROOT/'scripts/engine.py')
V=load('release', ROOT/'templates/native-kotlin/.github/release-tools/release_apk.py')
G=load('gen',ROOT/'scripts/create_project.py')
CERT='ab'*32; SHA='a'*40

def stream_api(run, artifacts, archive):
    responses=iter((run,artifacts))
    def api(path, binary=False, **kwargs):
        if binary:
            return kwargs['output'].write(archive)
        return next(responses)
    return api

class EngineTests(unittest.TestCase):
    def test_detect(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'pubspec.yaml').write_text('name: demo\n'); (p/'android').mkdir()
            self.assertIn('flutter',E.detect(p)['technologies'])
    def test_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            def git(*a): return subprocess.check_output(['git','-C',d,*a],stderr=subprocess.DEVNULL)
            git('init'); git('config','user.name','Test'); git('config','user.email','test@example.org'); (p/'source').write_text('first'); git('add','.'); git('commit','-m','first')
            x=E.fingerprint(p,CERT,'toolchain')['fingerprint']; self.assertEqual(x,E.fingerprint(p,CERT,'toolchain')['fingerprint']); self.assertNotEqual(x,E.fingerprint(p,'cd'*32,'toolchain')['fingerprint']); (p/'source').write_text('changed')
            with self.assertRaises(ValueError): E.fingerprint(p,CERT,'toolchain')
    def test_runs(self):
        base={'head_sha':SHA,'event':'workflow_dispatch','path':'.github/workflows/android-release.yml','head_repository':{'full_name':'o/r'},'id':1,'status':'completed','conclusion':'success'}
        self.assertEqual(E.classify_runs([base],'o/r',SHA)['decision'],'CHECK_EXISTING_ARTIFACT')
        self.assertEqual(E.classify_runs([dict(base,status='in_progress')],'o/r',SHA)['decision'],'WAIT_FOR_EXISTING_RUN')
        self.assertEqual(E.classify_runs([dict(base,head_sha='b'*40)],'o/r',SHA)['decision'],'BUILD_CANDIDATE')
    def test_archive(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('app-release.apk',b'abc')
        self.assertEqual(E.artifact_hash(b.getvalue())['sha256'],hashlib.sha256(b'abc').hexdigest())
        with zipfile.ZipFile(b,'a') as z: z.writestr('extra.apk',b'x')
        with self.assertRaises(ValueError): E.artifact_hash(b.getvalue())
    def test_metrics(self):
        r=E.metrics({'startup_ms':100,'peak_rss_mb':50},{'startup_ms':120,'peak_rss_mb':45},10)
        self.assertEqual(r['status'],'FAIL'); self.assertEqual(r['regressions'],['startup_ms'])
    def test_compose(self):
        with tempfile.TemporaryDirectory() as d:
            p=G.generate(Path(d)/'app','Example','org.example.app','compose')
            self.assertIn('setContent {', (p/'app/src/main/java/org/example/app/MainActivity.kt').read_text()); self.assertIn('org.jetbrains.kotlin.plugin.compose',(p/'app/build.gradle.kts').read_text())
    def test_elf(self):
        # Synthetic ELF64 header plus one PT_LOAD; tests parser, not Android loader.
        hdr=b'\x7fELF'+bytes([2,1,1])+bytes(9)+struct.pack('<HHIQQQIHHHHHH',3,183,1,0,64,0,0,64,56,1,0,0,0)
        def elf(a): return hdr+struct.pack('<IIQQQQQQ',1,5,0,0,0,120,120,a)
        self.assertEqual(V.check_elf(elf(16384),'arm64-v8a')['machine'],183)
        with self.assertRaises(ValueError): V.check_elf(elf(4096),'arm64-v8a')
        with self.assertRaises(ValueError): V.check_elf(elf(16384),'x86_64')
if __name__=='__main__': unittest.main()

class AdditionalTests(unittest.TestCase):
    def test_remote(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('app-release.apk',b'abc')
        archive=b.getvalue(); digest=hashlib.sha256(b'abc').hexdigest()
        run={'head_sha':SHA,'event':'workflow_dispatch','path':E.WORKFLOW,'head_repository':{'full_name':'o/r'},'status':'completed','conclusion':'success'}
        artifacts={'total_count':1,'artifacts':[{'name':E.ARTIFACT,'id':10,'expired':False,'size_in_bytes':len(archive),'digest':'sha256:'+hashlib.sha256(archive).hexdigest()}]}
        with patch.object(E,'gh_api',side_effect=stream_api(run,artifacts,archive)): self.assertEqual(E.verify_remote('o/r',SHA,1,digest)['status'],'REMOTE_ARTIFACT_MATCHED')
        with patch.object(E,'gh_api',side_effect=stream_api(run,artifacts,archive)):
            with self.assertRaises(ValueError): E.verify_remote('o/r',SHA,1,'c'*64)
        artifacts['artifacts'][0]['digest']='sha256:'+'0'*64
        with patch.object(E,'gh_api',side_effect=stream_api(run,artifacts,archive)):
            with self.assertRaises(ValueError): E.verify_remote('o/r',SHA,1,digest)
    def test_supply_chain(self):
        S=load('supply',ROOT/'scripts/supply_chain.py'); data=[{'group':'org.example','name':'demo','version':'1.0'}]
        self.assertEqual(S.sbom(data)['components'][0]['purl'],'pkg:maven/org.example/demo@1.0')
        self.assertEqual(S.vulnerabilities(data,lambda q:{'results':[{'vulns':[{'id':'CVE-example'}]}]})['status'],'REVIEW_REQUIRED')
        with self.assertRaises(ValueError): S.vulnerabilities(data,lambda q:{'results':[]})
    def test_wrapper_missing(self):
        S=load('wrapper',ROOT/'scripts/check_wrapper.py')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): S.verify(d)
