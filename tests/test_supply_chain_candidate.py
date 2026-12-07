import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import audit_dependencies as A

class CandidateSupplyChainTests(unittest.TestCase):
    def test_maven_scope_dedup_and_fail_closed(self):
        row={'group':'org.example','name':'sample','version':'1.0'}
        scopes={scope:[row] for scope in A.SCOPES}
        data={'schema':1,'scopes':scopes}
        components=A.maven_components(data)
        self.assertEqual(len(components),1)
        self.assertEqual(len(components[0]['properties']),4)
        self.assertEqual(A.inventory(components,'fixture')['bomFormat'],'CycloneDX')
        with self.assertRaises(ValueError):
            A.maven_components({'schema':1,'scopes':{}})
        with self.assertRaises(ValueError):
            A.maven_components({'schema':1,'scopes':{s:[] for s in A.SCOPES}})

    def test_python_and_osv_scopes(self):
        cs=A.python_components([SimpleNamespace(metadata={'Name':'Sample_Pkg'},version='1.2.3')])
        self.assertEqual(cs[0]['purl'],'pkg:pypi/sample-pkg@1.2.3')
        def send(rows):
            self.assertEqual(rows,[{'package':{'ecosystem':'PyPI','name':'sample-pkg'},'version':'1.2.3'}])
            return {'results':[{'vulns':[{'id':'GHSA-fixture'}]}]}
        self.assertEqual(A.scan(cs,send)['status'],'REVIEW_REQUIRED')
        self.assertEqual(A.scan(cs,lambda rows:{'results':[{}]})['status'],'NO_MATCHES_IN_COLLECTED_COMPONENTS')
        for bad in ({'results':[]},{'results':[{'next_page_token':'more'}]},{'results':[{'vulns':[{}]}]},{'results':[{'error':'blocked'}]}):
            with self.assertRaises(ValueError):
                A.scan(cs,lambda rows:bad)

    def test_no_network_on_inventory(self):
        from unittest.mock import patch
        with patch.object(A.supply_chain,'query',side_effect=AssertionError('unexpected network')):
            cs=A.python_components([SimpleNamespace(metadata={'Name':'Example'},version='1.0')])
            self.assertEqual(len(A.inventory(cs,'fixture')['components']),1)

    def test_resolved_buildscript_security_pins(self):
        pins={'org.example:lib':'2.0'}
        data={'scopes':{':buildscript:classpath':[{'group':'org.example','name':'lib','version':'2.0'}]}}
        A.verify_buildscript_security(data,pins)
        for version in ('1.0','3.0'):
            data['scopes'][':buildscript:classpath'][0]['version']=version
            with self.assertRaises(ValueError):
                A.verify_buildscript_security(data,pins)
        data['scopes'][':buildscript:classpath']=[]
        with self.assertRaises(ValueError):
            A.verify_buildscript_security(data,pins)
