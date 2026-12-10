from pathlib import Path
import tempfile
import unittest
from engines.safe_xml import parse_xml
from engines import design_handoff, brand

class DesignHandoffTests(unittest.TestCase):
    def test_optional_preset_and_hierarchy(self):
        spec=design_handoff.preset('industrial-monochrome','Example','1','FAST')
        self.assertEqual(brand.contrast_report(brand.manifest(spec))['status'],'PASS')
        data=design_handoff.hierarchy(spec,{'Button':{'fill':'themes.dark.primary','radius':'shape_dp.small'}},'ENTERPRISE')
        self.assertEqual(data['components']['Button']['radius']['value'],4)
        with self.assertRaises(ValueError): design_handoff.hierarchy(spec,{'Button':{'fill':'themes.missing.primary'}},'FAST')
        with self.assertRaises(ValueError): design_handoff.preset('unknown','Example','1','FAST')
    def test_prototype_bounds_and_escaping(self):
        spec={'title':'Test & design','width':360,'height':800,'elements':[{'id':'Button','kind':'button','x':16,'y':100,'width':160,'height':48,'label':'<Go>'}]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'screen.svg'
            self.assertEqual(design_handoff.prototype(spec,p,'STANDARD')['status'],'CONCEPT_GENERATED')
            parse_xml(p.read_bytes())
            self.assertIn('&lt;Go&gt;',p.read_text())
            spec['elements'][0]['x']=300
            with self.assertRaises(ValueError): design_handoff.prototype(spec,Path(d)/'bad.svg','STANDARD')
