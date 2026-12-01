from pathlib import Path
import tempfile
import unittest
from engines import design_extract, interaction

class VisualExtensionsTests(unittest.TestCase):
    def test_extract_android_and_web(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'source'; root.mkdir()
            res=root/'app/src/main/res/values-night'; res.mkdir(parents=True)
            (res/'colors.xml').write_text('<resources><color name="primary">#123456</color><dimen name="space">16dp</dimen></resources>')
            (root/'Theme.kt').write_text('val Primary = Color(0xFF123456)\nval Gap = 8.dp')
            (root/'style.css').write_text(':root { --brand-primary: #123456; }')
            (root/'build').mkdir(); (root/'build/ignore.kt').write_text('val Ignored = Color(0xFF000000)')
            (res/'bad.xml').write_text('<!DOCTYPE x [<!ENTITY a "x">]><resources/>')
            r=design_extract.export(root,Path(d)/'out','ENTERPRISE')
            self.assertEqual(r['records'],5)
            self.assertEqual(r['skipped'],1)
            self.assertIn('values-night',(Path(d)/'out/DESIGN.md').read_text())
            with self.assertRaises(ValueError): design_extract.export(root,root/'report','FAST')
    def test_interaction_review(self):
        item={'id':'Intro','duration_ms':200,'curve':[0.2,0,0.2,1],'frequency':'intro','essential':False,
              'respects_system_scale':True,'interruptible':True,'immediate_feedback':True,'reduced_motion_alternative':True,
              'seam':{'exit_velocity':[100,0],'entry_velocity':[100,0]}}
        self.assertEqual(interaction.review([item])['status'],'PASS_DECLARED_CONFIG')
        item['seam']['entry_velocity']=[-100,0]
        self.assertEqual(interaction.review([item])['status'],'REVIEW')
