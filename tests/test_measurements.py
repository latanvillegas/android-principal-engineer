import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'scripts'))
import performance as P, dependency_graph as D
class Tests(unittest.TestCase):
    def test_pss(self): self.assertEqual(P.meminfo('  TOTAL PSS: 1234 TOTAL RSS: 3434'),{'pss_kib':1234})
    def test_ambiguous(self):
        with self.assertRaises(ValueError): P.meminfo('TOTAL PSS: 12\nTOTAL PSS: 13')
    def test_samples(self):
        b={'device':'fixture','workload':'counter','method':'pss','package':'org.example.app','variant':'release','samples':{'pss_kib':[10,10,10,10,10]}}
        a=dict(b,samples={'pss_kib':[15,15,15,15,15]}); self.assertEqual(P.compare(b,a,10)['status'],'FAIL')
        with self.assertRaises(ValueError): P.compare(b,dict(a,device='other'),10)
    def test_graph(self):
        r=D.convert({'scope':':app:releaseRuntimeClasspath','components':[{'group':'org.example','name':'x','version':'1.0'}],'edges':[{'from':'project :app','to':'org.example:x:1.0'}]})
        self.assertEqual(r['sbom']['components'][0]['purl'],'pkg:maven/org.example/x@1.0'); self.assertEqual(len(r['resolved_edges']),1)
    def test_graph_bad(self):
        with self.assertRaises(ValueError): D.convert({'scope':'debug','edges':[]})
