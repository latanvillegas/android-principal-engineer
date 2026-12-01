import hashlib, json, sqlite3, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from engines import design, motion, database, safety, planning, ci_economy, diagnostics, reporting, measurements, evaluation
from engines.common import digest

class OfflineTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d=Path(t.name)
    def test_contrast_known(self):
        self.assertAlmostEqual(design.contrast('#FFFFFF','#000000'),21)
        self.assertEqual(design.audit_pairs([{'foreground':'#FFFFFF','background':'#FFFFFF'}])['status'],'FAIL')
    def test_palette_accessible_pairs(self):
        for seed in ('#123456','#FFFFFF','#000000','#FF0000','#00FF00'):
            data=design.palette(seed)
            for theme in data['themes'].values():
                for key in ('background','surface','primary','error','success','warning'):
                    self.assertGreaterEqual(design.contrast(theme[key],theme['on_'+key]),4.5)
    def test_bad_color(self):
        with self.assertRaises(ValueError): design.palette('"<script>')
    def test_export(self):
        import xml.etree.ElementTree as ET
        dest=self.d/'tokens'; design.export('#316DCE',dest)
        for p in dest.rglob('*.xml'): self.assertEqual(ET.parse(p).getroot().tag,'resources')
        self.assertIn('object Dark',(dest/'DesignTokens.kt').read_text())
        with self.assertRaises(FileExistsError): design.export('#316DCE',dest)
    def test_icon(self):
        from PIL import Image
        import xml.etree.ElementTree as ET
        p=self.d/'icon'; design.icon('#123456',p)
        with Image.open(p/'store/icon.png') as im: self.assertEqual(im.size,(512,512)); im.verify()
        self.assertIsNotNone(ET.parse(p/'res/mipmap-anydpi-v33/ic_launcher.xml').getroot().find('monochrome'))
        self.assertTrue((p/'res/mipmap-mdpi/ic_launcher.png').exists())
    def test_preview(self):
        p=self.d/'preview.html'; design.playground('#ABCDEF',p); s=p.read_text()
        self.assertIn('prefers-reduced-motion',s); self.assertIn('aria-live',s); self.assertNotIn('__DATA__',s); self.assertNotIn('https://',s)
    def test_motion(self):
        x={'id':'tap','duration_ms':500,'curve':[.2,0,.3,1],'frequency':'frequent','respects_system_scale':False,'essential':False}
        self.assertEqual(len(motion.audit([x])['animations'][0]['flags']),2)
        self.assertEqual(motion.audit([dict(x,duration_ms=180,respects_system_scale=True)])['status'],'PASS_DECLARED_CONFIG')
        with self.assertRaises(ValueError): motion.audit([dict(x,curve=[2,0,0,1])])
    def db(self,name='db.sqlite',index=False,version=1):
        p=self.d/name
        with sqlite3.connect(p) as c:
            c.execute('CREATE TABLE items(id INTEGER PRIMARY KEY, name TEXT)'); c.execute('INSERT INTO items VALUES(1,\'test\')'); c.execute(f'PRAGMA user_version={version}')
            if index: c.execute('CREATE INDEX name_idx ON items(name)')
        return p
    def test_sql_index(self):
        p=self.db(index=True); before=p.read_bytes(); result=database.plan(p,'SELECT * FROM items WHERE name=?',['test'])
        self.assertTrue(any('name_idx' in x['detail'] for x in result['plan'])); self.assertEqual(p.read_bytes(),before)
    def test_sql_read_only(self):
        p=self.db(); before=p.read_bytes()
        for q in ('DELETE FROM items','SELECT 1; DELETE FROM items','WITH x AS (SELECT 1) DELETE FROM items','SELECT load_extension(\'foo\')'):
            with self.assertRaises((ValueError,sqlite3.Error)): database.plan(p,q,[])
        self.assertEqual(p.read_bytes(),before)
    def test_sql_migration(self):
        a=database.snapshot(self.db('a.db')); b=database.snapshot(self.db('b.db',True,2)); self.assertEqual(database.compare(a,b)['status'],'PASS_SCHEMA_CHECK')
        self.assertEqual(database.compare(a,dict(b,version=1))['status'],'REVIEW')
        self.assertEqual(database.compare(b,a)['status'],'REVIEW')
    def test_guard(self):
        self.assertEqual(safety.assess(['./gradlew','assembleRelease'])['status'],'REVIEW')
        for cmd in (['gradle','assembleDebug'],['gradlew','bundleRelease']): self.assertEqual(safety.assess(cmd)['status'],'BLOCK')
        self.assertEqual(safety.assess(['gradlew','assembleDebug'],artifact='debug')['status'],'REVIEW')
        self.assertEqual(safety.assess(['gradlew','bundleRelease'],artifact='aab')['status'],'REVIEW')
        self.assertEqual(safety.assess(['gradlew','assembleRelease'],enterprise=True)['status'],'REVIEW')
        self.assertEqual(safety.assess(['gradlew','assembleRelease'],enterprise=True,ci=True)['status'],'REVIEW')
        for cmd in (['git','reset','--hard'],['git','push','--force'],['bash','-c','rm -rf /'],['rm','-rf','/'],['gh','release','create','v1']): self.assertEqual(safety.assess(cmd)['status'],'REVIEW')
        self.assertEqual(safety.assess(['git','status'])['status'],'ALLOW_READ_ONLY')
    def test_guard_artifact_conflicts(self):
        for artifact, tasks in (
            ('release', ['assembleDebug']),
            ('release', ['bundleRelease']),
            ('debug', ['assembleDebug', ':app:assembleRelease']),
            ('aab', ['bundleRelease', ':app:packageRelease']),
            ('aab', ['assembleDebug', 'bundleRelease']),
            ('release', ['-PapeArtifact=debug', 'assembleRelease']),
            ('debug', ['-PapeArtifact=release', 'assembleDebug']),
        ):
            with self.subTest(artifact=artifact, tasks=tasks):
                self.assertEqual(safety.assess(['gradlew', *tasks], artifact=artifact)['status'], 'BLOCK')
        for artifact, task in (('release', 'assembleRelease'), ('debug', 'assembleDebug'), ('aab', 'bundleRelease')):
            with self.subTest(artifact=artifact):
                self.assertEqual(safety.assess(['gradlew', '-PapeArtifact='+artifact, task], artifact=artifact)['status'], 'REVIEW')
        self.assertEqual(safety.assess(['gradlew', 'assembleDebug'], artifact='debug', enterprise=True, ci=True)['status'], 'BLOCK')
    def task(self,id,reads=(),writes=(),deps=()): return {'id':id,'reads':list(reads),'writes':list(writes),'depends_on':list(deps),'acceptance':'Observable result'}
    def test_schedule_conflict(self):
        a=self.task('A',writes=['app/src']); b=self.task('B',reads=['app/src/Main.kt']); c=self.task('C',writes=['docs']); d=self.task('D',deps=['A','B','C'])
        self.assertEqual(planning.schedule([a,b,c,d])['waves'],[['A','C'],['B'],['D']])
    def test_schedule_cycle(self):
        with self.assertRaises(ValueError): planning.schedule([self.task('A',deps=['B']),self.task('B',deps=['A'])])
        with self.assertRaises(ValueError): planning.schedule([self.task('A',writes=['../outside'])])
    def test_trace(self):
        p=self.d/'test.txt'; p.write_text('verified fixture'); h=digest(p.read_bytes()); spec={'requirements':[{'id':'R1','acceptance':'Works'}],'tests':[{'id':'T1','requirements':['R1'],'state':'PASS','evidence_file':'test.txt','sha256':h}]}
        self.assertEqual(planning.trace(spec,self.d)['status'],'PASS_RECORDED'); p.write_text('tampered')
        with self.assertRaises(ValueError): planning.trace(spec,self.d)
        spec['tests'][0]['state']='PENDING'; self.assertEqual(planning.trace(spec,self.d)['status'],'INCOMPLETE')
    def test_trace_missing_requirement(self):
        self.assertEqual(planning.trace({'requirements':[{'id':'R','acceptance':'Works'}],'tests':[]},self.d)['status'],'INCOMPLETE')
    def test_forecast(self):
        r=ci_economy.forecast([5,6,7,8,9]); self.assertEqual(r['observed_median_minutes'],7); self.assertEqual(r['hard_reservation_minutes'],55); self.assertEqual(r['forecast_minutes'],11)
        with self.assertRaises(ValueError): ci_economy.forecast([1,2])
    def test_diagnostics(self):
        text='secret_value=XYZ\nCould not resolve artifact\njava.lang.OutOfMemoryError'; r=diagnostics.classify(text)
        self.assertEqual({i['category'] for i in r['hypotheses']},{'DEPENDENCY','OOM'}); self.assertNotIn('XYZ',json.dumps(r))
    def test_dashboard(self):
        p=self.d/'report.html'; r=reporting.dashboard({'project':'<script>alert(1)</script>','builds':[{'id':'Run1','status':'success','runner_minutes':5,'evidence_sha256':'a'*64},{'id':'Run2','status':'pending','evidence_sha256':'b'*64}]},p)
        self.assertEqual(r['recorded_minutes'],5); self.assertEqual(r['known_duration_records'],1); self.assertIn('&lt;script&gt;',p.read_text()); self.assertIn('Unknown',p.read_text())
    def test_diagram(self):
        p=self.d/'architecture.md'; graph={'nodes':[{'id':'UI','label':'User interface'},{'id':'DB','label':'SQLite'}],'edges':[['UI','DB']]}; reporting.architecture(graph,p)
        self.assertIn('n_UI --> n_DB',p.read_text())
        with self.assertRaises(ValueError): reporting.architecture(dict(graph,edges=[['UI','Other']]),self.d/'bad.md')
    def test_frames(self):
        text='Total frames rendered: 100\nJanky frames: 5 (5.00%)\n50th percentile: 8ms\n90th percentile: 13ms\n95th percentile: 20ms\n99th percentile: 30ms\n'; self.assertEqual(measurements.frames(text)['jank_percent'],5)
        with self.assertRaises(ValueError): measurements.frames(text.replace('Janky frames: 5','Janky frames: 105'))
    def test_apk_sizes(self):
        p=self.d/'app.apk'
        with zipfile.ZipFile(p,'w') as z: z.writestr('AndroidManifest.xml','fixture'); z.writestr('classes.dex',b'1234'); z.writestr('res/a',b'123')
        self.assertEqual(measurements.apk_sizes(p)['categories']['dex']['uncompressed_bytes'],4)
    def test_evaluation_incomplete(self):
        r=evaluation.evaluate([{'id':'Guard'}],[],self.d); self.assertEqual(r['status'],'INCOMPLETE')
    def test_evaluation_recorded(self):
        records=[]
        for arm in ('control','skill'):
            for i in range(1,6):
                p=self.d/f'{arm}-{i}.txt'; p.write_text(f'Synthetic fixture {arm}-{i}, not an independent run'); h=digest(p.read_bytes())
                records.append({'case':'Guard','arm':arm,'rep':i,'pass':arm=='skill','fresh_context':True,'manual_review':True,'transcript':p.name,'sha256':h})
        self.assertEqual(evaluation.evaluate([{'id':'Guard'}],records,self.d)['cases']['Guard']['status'],'OBSERVED_IMPROVEMENT')
        with self.assertRaises(ValueError): evaluation.evaluate([{'id':'Guard'}],records+[records[0]],self.d)
        with self.assertRaises(ValueError): evaluation.evaluate([{'id':'Guard'}],records+[dict(records[0],rep=6)],self.d)
    def test_git_fingerprint(self):
        root=self.d/'repo'; root.mkdir()
        def git(*args): return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.DEVNULL).decode().strip()
        git('init'); git('config','user.email','fixture@example.invalid'); git('config','user.name','Fixture')
        (root/'README.md').write_text('old'); (root/'build.gradle.kts').write_text('old'); git('add','.'); git('commit','-m','base'); a=git('rev-parse','HEAD')
        (root/'README.md').write_text('new'); git('commit','-am','docs'); b=git('rev-parse','HEAD')
        def cand(a,b,exclude=()): return ci_economy.candidate(root,a,b,'a'*64,'b'*64,exclude)['status']
        self.assertEqual(cand(a,b),'BUILD_INPUTS_CHANGED'); self.assertEqual(cand(a,b,['README.md']),'REVIEW_EQUIVALENT_INPUTS')
        with self.assertRaises(ValueError): cand(a,b,['build.gradle.kts'])
        (root/'build.gradle.kts').write_text('new')
        with self.assertRaises(ValueError): cand(a,b)
        git('commit','-am','code'); c=git('rev-parse','HEAD'); self.assertEqual(cand(b,c,['README.md']),'BUILD_INPUTS_CHANGED')
    def test_cli(self):
        p=self.d/'guard.json'; p.write_text(json.dumps(['gradlew','assembleDebug'])); r=subprocess.run([sys.executable,str(ROOT/'scripts/quality_engine.py'),'guard',str(p)],capture_output=True,text=True)
        self.assertEqual(r.returncode,1); self.assertEqual(json.loads(r.stdout)['status'],'BLOCK')
    def test_schedule_case_conflict(self):
        self.assertEqual(planning.schedule([self.task('A',writes=['App/Main.kt']),self.task('B',writes=['app/main.kt'])])['waves'],[['A'],['B']])
    def test_template_examples(self):
        base=ROOT/'templates/quality'
        for command,file in [('contrast','contrast.json'),('motion','motion.json'),('schedule','tasks.json'),('forecast','durations.json'),('guard','command.json')]:
            r=subprocess.run([sys.executable,str(ROOT/'scripts/quality_engine.py'),command,str(base/file)],capture_output=True,text=True); self.assertEqual(r.returncode,0,r.stderr); json.loads(r.stdout)
    def test_cli_device_auth(self):
        r=subprocess.run([sys.executable,str(ROOT/'scripts/quality_engine.py'),'adb-frames','serial','com.example.app'],capture_output=True,text=True); self.assertEqual(r.returncode,2)
if __name__=='__main__': unittest.main()
