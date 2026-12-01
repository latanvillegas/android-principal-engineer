import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from engines import diagrams, assets

class DiagramAssetTests(unittest.TestCase):
    def test_diagram_sources(self):
        data={'nodes':[{'id':'UI','label':'Android UI'},{'id':'DB','label':'Database'}],'edges':[['UI','DB','read']]}
        self.assertIn('N0 -->|read| N1',diagrams.sources(data,'mermaid'))
        self.assertIn('N0 -> N1 : read',diagrams.sources(data,'plantuml'))
        graph=json.loads(diagrams.sources(data,'excalidraw'))
        self.assertEqual(graph['type'],'excalidraw')
        self.assertEqual(sum(x['type']=='arrow' for x in graph['elements']),1)
        for kind,marker in [('sequence','sequenceDiagram'),('state','stateDiagram-v2'),('class','classDiagram')]:
            self.assertIn(marker,diagrams.sources(dict(data,kind=kind),'mermaid'))
        er=dict(data,kind='er',edges=[['UI','DB','owns','one','zero-many']])
        self.assertIn('||--o{',diagrams.sources(er,'mermaid'))
        self.assertIn('"0..*"',diagrams.sources(er,'plantuml'))
        with self.assertRaises(ValueError): diagrams.sources(dict(data,kind='er'),'mermaid')
        with self.assertRaises(ValueError): diagrams.sources(dict(data,edges=[['UI','missing']]),'mermaid')
    def test_asset_batch_preserves_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'source'; root.mkdir(); src=root/'icon.png'
            Image.new('RGBA',(20,10),(20,40,60,128)).save(src)
            before=src.read_bytes()
            spec=[{'source':'icon.png','name':'icon','format':'png','width':48,'height':48},
                  {'source':'icon.png','name':'icon','format':'webp','width':72,'height':72,'fit':'cover'}]
            out=Path(d)/'out'; r=assets.batch(root,spec,out)
            self.assertEqual(r['status'],'EXPORT_VERIFIED')
            self.assertEqual(src.read_bytes(),before)
            self.assertEqual(len(r['items']),2)
            with Image.open(out/'icon.png') as image:
                self.assertEqual(image.size,(48,48))
                self.assertEqual(image.getpixel((0,0))[3],0)
            with self.assertRaises(FileExistsError): assets.batch(root,spec,out)
            with self.assertRaises(ValueError): assets.batch(root,[dict(spec[0],source='../outside.png')],Path(d)/'bad')
