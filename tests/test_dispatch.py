import unittest
from engines import dispatch

class DispatchTests(unittest.TestCase):
    def task(self,id,resources=(),depends=()):
        return {'id':id,'context':'Investigate '+id,'reads':[],'writes':['src/'+id],
                'depends_on':list(depends),'resources':list(resources),'acceptance':'Verified tests'}
    def test_exclusive_resource_and_dependencies(self):
        tasks=[self.task('A',['device']),self.task('B',['DEVICE']),self.task('C'),self.task('D',depends=['A','B'])]
        plan=dispatch.prepare(tasks,'STANDARD')
        self.assertEqual(plan['status'],'PLAN_ONLY')
        self.assertEqual(plan['waves'],[['A','C'],['B'],['D']])
        self.assertIn('No agent has been launched',plan['note'])
    def test_review_scope_and_evidence(self):
        task=self.task('A')
        result={'id':'A','state':'PASS','changed_files':['src/A/file.kt'],'evidence_sha256':'a'*64}
        self.assertEqual(dispatch.review([task],[result],'PRODUCTION')['status'],'DECLARED_RECORDS_ONLY')
        self.assertEqual(dispatch.review([task],[dict(result,changed_files=['src/B/file.kt'])],'PRODUCTION')['status'],'REVIEW')
        self.assertEqual(dispatch.review([task],[],'FAST')['status'],'REVIEW')
