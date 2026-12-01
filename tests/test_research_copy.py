import tempfile
from pathlib import Path
import unittest
from engines import research, copy_review

class ResearchCopyTests(unittest.TestCase):
    def test_research_routes(self):
        for state in research.STOP:
            self.assertEqual(research.route({'status':state},'FAST')['action'],'STOP')
        self.assertEqual(research.route({'status':'INCOMPLETE'},'STANDARD')['action'],'REVIEW_AUTHORIZED_READ_ONLY_ALTERNATIVE')
        self.assertEqual(research.route({'status':'OK'},'ENTERPRISE')['action'],'USE_RETRIEVED_EVIDENCE')
    def test_evidence_scope(self):
        r={'id':'a','url':'https://example.org/docs','date':'2026-12-01','kind':'official','scope':'metadata','claim':'title only'}
        self.assertEqual(research.evidence([r],'PRODUCTION')['records'][0]['scope'],'metadata')
        with self.assertRaises(ValueError): research.evidence([dict(r,url='https://a:secret@example.org/')],'FAST')
    def test_resource_arguments(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a.xml'; b=Path(d)/'b.xml'
            a.write_text('<resources><string name="msg">%1$s has %2$d</string><plurals name="count"><item quantity="one">%d item</item><item quantity="other">%d items</item></plurals></resources>')
            b.write_text('<resources><string name="msg">%2$d de %1$s</string><plurals name="count"><item quantity="other">%d elementos</item></plurals></resources>')
            self.assertEqual(copy_review.compare(a,b,'STANDARD')['status'],'PASS_DECLARED_CONFIG')
            b.write_text('<resources><string name="msg">%1$d</string></resources>')
            self.assertEqual(copy_review.compare(a,b,'STANDARD')['status'],'REVIEW')
            b.write_text('<!DOCTYPE resources [<!ENTITY x "unsafe">]><resources/>')
            with self.assertRaises(ValueError): copy_review.compare(a,b,'FAST')
