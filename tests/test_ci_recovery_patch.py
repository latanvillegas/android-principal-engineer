import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import controller as C
from test_v4 import api_for, run, SHA

def job(name, conclusion='success'):
    return {'name':name,'status':'completed','conclusion':conclusion,'started_at':'2026-01-01T00:00:00Z','completed_at':'2026-01-01T00:01:00Z'}

class RecoveryPatch(unittest.TestCase):
    def test_successful_build_blocks_full_retry(self):
        result=C.remote_plan('o/r',SHA,110,api_for([run()],[job('build'),job('sign','failure')]))
        self.assertEqual(result['decision'],'VERIFY_EXISTING')
        self.assertEqual(result['successful_runs'],[])
        self.assertIn('sign-only recovery',result['note'])

    def test_failed_build_can_retry(self):
        result=C.remote_plan('o/r',SHA,110,api_for([run()],[job('build','failure')]))
        self.assertEqual(result['decision'],'DISPATCH_CANDIDATE')

    def test_prior_attempt_successful_build_blocks(self):
        base=api_for([dict(run(),run_attempt=2)])
        def api(path):
            if '/attempts/1/' in path: return {'total_count':2,'jobs':[job('build'),job('sign','failure')]}
            if '/attempts/2/' in path: return {'total_count':1,'jobs':[job('sign','failure')]}
            return base(path)
        self.assertEqual(C.remote_plan('o/r',SHA,180,api)['decision'],'VERIFY_EXISTING')

    def test_dispatch_does_not_send_after_build_success(self):
        from tempfile import TemporaryDirectory
        from contextlib import closing
        with TemporaryDirectory() as d, closing(C.open_db(Path(d)/'state.db')) as db:
            with self.assertRaisesRegex(ValueError,'VERIFY_EXISTING'):
                C.dispatch(db,'o/r',SHA,110,True,api_for([run()],[job('build'),job('sign','failure')]),lambda: self.fail('unexpected dispatch'))
            self.assertEqual(db.execute('SELECT count(*) FROM dispatches').fetchone()[0],0)

    def test_sign_job_no_gradle_and_conditional_java(self):
        import yaml
        w=yaml.load((ROOT/'templates/native-kotlin/.github/workflows/android-release.yml').read_text(),Loader=yaml.BaseLoader)
        sign=w['jobs']['sign']; steps=sign['steps']; actions=[s for s in steps if 'uses' in s]
        self.assertEqual(set(w['jobs']),{'build','sign','cleanup'})
        self.assertEqual(sign['needs'],'build')
        self.assertNotIn('gradle',str(sign).lower())
        self.assertNotIn('assembleRelease',str(sign))
        java=next(s for s in actions if 'setup-java' in s['uses'])
        self.assertEqual(java['if'],"steps.signing-java.outputs.setup == 'true'")
        self.assertEqual(steps[-1]['if'],'always()')
        self.assertIn('verified-apk',steps[-1]['run'])
