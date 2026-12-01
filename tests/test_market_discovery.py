import csv
from pathlib import Path
import tempfile
import unittest
from engines import market_research as m, discovery

class MarketTests(unittest.TestCase):
    def spec(self):
        metric={'value':0,'source':'https://example.org/data','date':'2026-12-01','kind':'measured'}
        row={'keyword':'=unsafe','cluster':'Apps','intent':'commercial','priority':'high','volumes':{'PE':metric,'US':None}}
        return {'platform':'google-play','regions':['PE','US'],'keywords':[row]}
    def test_unknown_zero_and_region_validation(self):
        spec=self.spec()
        r=m.dataset(spec,'STANDARD'); s=m.summary(r)[0]
        self.assertEqual(s['PE_complete_total'],0)
        self.assertIsNone(s['US_known_sum'])
        self.assertEqual(s['US_unknown_count'],1)
        with self.assertRaises(ValueError): m.dataset(dict(spec,regions=['GLOBAL','PE']),'FAST')
        with self.assertRaises(ValueError): m.dataset(dict(spec,regions=['PE']),'FAST')
    def test_export_csv_formula_and_preserve(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'market'
            m.export(self.spec(),out,'PRODUCTION')
            with (out/'keywords.csv').open() as f: row=next(csv.DictReader(f))
            self.assertEqual(row['keyword'],"'=unsafe")
            self.assertEqual(row['volume_US_value'],'')
            self.assertEqual(row['volume_PE_value'],'0')
            with self.assertRaises(FileExistsError): m.export(self.spec(),out,'FAST')
    def test_optional_excel(self):
        try: from openpyxl import load_workbook
        except ImportError: self.skipTest('Optional Excel exporter not installed')
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'market'; m.export(self.spec(),out,'FAST',xlsx=True)
            wb=load_workbook(out/'keyword-research.xlsx')
            try:
                self.assertEqual(wb.sheetnames,['Clusters','Keywords','Competitors and gaps'])
                self.assertEqual(wb['Keywords']['A2'].data_type,'s')
                self.assertEqual(wb['Keywords']['A2'].value,'=unsafe')
            finally: wb.close()
    def test_static_discovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'page.html'
            p.write_text('<html lang="es"><head><title>Example</title><meta name="description" content="Demo"><link rel="canonical" href="https://example.org/"></head><body><h1>Example</h1></body></html>')
            self.assertEqual(discovery.audit(p,'STANDARD')['status'],'PASS_DECLARED_CONFIG')
            p.write_text('<html><meta name="robots" content="noindex"></html>')
            self.assertEqual(discovery.audit(p,'PRODUCTION')['status'],'REVIEW')
        self.assertEqual(discovery.claims([{'claim':'Example','status':'unknown'}],'FAST')['status'],'REVIEW')
