import io
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
from engines import color_binary as cb, color_intelligence as ci


def pack(fmt,*args): return struct.pack('<'+fmt,*args)


def chunk(kind,header=b'',body=b''):
    body+=b'\0'*(-len(body)%4)
    return pack('HHI',kind,8+len(header),8+len(header)+len(body))+header+body


def pool(strings,utf8=True):
    offsets=[]; data=b''
    for s in strings:
        offsets.append(len(data)); units=len(s.encode('utf-16-le'))//2
        if utf8:
            b=s.encode('utf-8'); data+=pack('BB',units,len(b))+b+b'\0'
        else: data+=pack('H',units)+s.encode('utf-16-le')+b'\0\0'
    return chunk(1,pack('IIIII',len(strings),0,256 if utf8 else 0,28+len(strings)*4,0),pack('I'*len(offsets),*offsets)+data)


def val(kind,n): return pack('HBBI',8,0,kind,n)


def entry(key,kind,n,compact=False):
    return pack('HHI',key,8|(kind<<8),n) if compact else pack('HHI',8,0,key)+val(kind,n)


def resource_type(tid,rows,flags=0,config=None):
    config=config or pack('I',4)
    offsets=b''; data=b''
    for idx,row in rows:
        off=len(data)
        if flags==1: offsets+=pack('HH',idx,off//4)
        elif flags==2: offsets+=pack('H',off//4 if row is not None else 0xffff)
        else: offsets+=pack('I',off if row is not None else 0xffffffff)
        if row is not None: data+=row
    offsets+=b'\0'*(-len(offsets)%4)
    return chunk(0x201,pack('BBHII',tid,flags,0,len(rows),20+len(config)+len(offsets))+config,offsets+data)


def arsc():
    types=pool(['color','mipmap','style'],False); keys=pool(['a','b','c','d','icon','alias','theme'])
    name='com.test'.encode('utf-16-le').ljust(256,b'\0')
    full=resource_type(1,[(0,entry(0,28,0x80123456)),(1,entry(1,29,0xffabcdef)),(2,entry(2,30,0x88aabbcc)),(3,entry(3,31,0xff112233,True))])
    sparse=resource_type(2,[(4,entry(4,3,0)),(10,entry(5,1,0x7f020004))],1)
    bag=pack('HHIII',16,1,6,0,1)+pack('I',0x01010000)+val(28,0xff123456)
    offset16=resource_type(3,[(0,None),(1,bag)],2)
    pkg=chunk(0x200,pack('I',0x7f)+name+pack('IIIII',288,0,288+len(types),0,0),types+keys+full+sparse+offset16)
    return chunk(2,pack('I',1),pool(['res/a.png'])+pkg)


def axml(tag='application',attr='icon',kind=1,n=0x7f02000a):
    strings=['manifest',tag,attr,cb.ANDROID]
    def start(idx,attrs=b''):
        return chunk(0x102,pack('II',1,0xffffffff),pack('IIHHHHHH',0xffffffff,idx,20,20,len(attrs)//20,0,0,0)+attrs)
    def end(idx): return chunk(0x103,pack('II',1,0xffffffff),pack('II',0xffffffff,idx))
    attrs=pack('III',3,2,0xffffffff)+val(kind,n)
    return chunk(3,body=pool(strings)+start(0)+start(1,attrs)+end(1)+end(0))


class BinaryTests(unittest.TestCase):
    def test_all_color_types_sparse_offset16_compact_map(self):
        result=cb.table(arsc()); self.assertEqual(result['status'],'STATIC_PARSED')
        colors=[x['value'] for x in result['entries'] if x['type_name']=='color']
        self.assertEqual([x['type'] for x in colors],[28,29,30,31])
        self.assertEqual([x['argb'] for x in colors],['#80123456','#FFABCDEF','#88AABBCC','#FF112233'])
        self.assertEqual(result['entries'][-1]['items'][0]['argb'],'#FF123456')
        self.assertEqual(result['entries'][-1]['id'],'0x7F030001')
        self.assertEqual(result['entries'][-2]['id'],'0x7F02000A')

    def test_manifest_alias(self):
        manifest=cb.xml(axml()); self.assertEqual(manifest['nodes'][1]['attributes'][0]['resource_id'],'0x7F02000A')
        links=cb.launcher_paths(cb.table(arsc()),manifest)
        self.assertEqual(links['paths'],['res/a.png']); self.assertFalse(links['unresolved_ids'])

    def test_binary_xml_color_and_attribute(self):
        for kind,n in ((28,0x80112233),(2,0x01010000),(7,0x02010000)):
            result=cb.xml(axml('item','color',kind,n))['nodes'][1]['attributes'][0]
            self.assertEqual(result['type'],kind)
            if kind==28: self.assertEqual(result['argb'],'#80112233')

    def test_truncated_and_malformed(self):
        for parser,raw in ((cb.table,arsc()),(cb.xml,axml())):
            for size in (0,7,len(raw)-1):
                with self.assertRaises(ValueError): parser(raw[:size])
            for off in (0,4):
                bad=bytearray(raw); bad[off:off+4]=b'\xff'*4
                with self.assertRaises(ValueError): parser(bytes(bad))
        with self.assertRaises(ValueError): cb.xml(chunk(3,body=pool(['x'])))

    def test_apk_compiled_integration(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'x.apk'; image=io.BytesIO(); Image.new('RGB',(2,2),'red').save(image,format='PNG')
            with zipfile.ZipFile(path,'w') as z:
                z.writestr('resources.arsc',arsc()); z.writestr('AndroidManifest.xml',axml()); z.writestr('res/a.png',image.getvalue()); z.writestr('res/color/state.xml',axml('item','color',28,0xff123456))
            before=path.read_bytes(); report=ci.apk(path)
            self.assertEqual(report['resource_table'],'STATIC_PARSED'); self.assertEqual(report['manifest'],'STATIC_PARSED')
            self.assertEqual(report['raster_candidates'][0]['selection'],'manifest-referenced-resource')
            self.assertEqual(report['compiled_xml']['res/color/state.xml']['nodes'][1]['attributes'][0]['argb'],'#FF123456')
            self.assertEqual(path.read_bytes(),before)

    def test_missing_and_invalid_binary_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'x.apk'
            with zipfile.ZipFile(path,'w') as z: z.writestr('AndroidManifest.xml',b'bad')
            report=ci.apk(path); self.assertEqual(report['status'],'INCOMPLETE'); self.assertEqual(len(report['binary_errors']),2)

    def test_adaptive_layer_traversal(self):
        data=cb.table(arsc()); data['entries'].append({'id':'0x7F020004','value':{'kind':'string','text':'res/adaptive.xml'}})
        data['entries'].append({'id':'0x7F02000B','value':{'kind':'string','text':'res/foreground.png'}})
        compiled={'res/adaptive.xml':{'nodes':[{'tag':'adaptive-icon','depth':1,'attributes':[]},{'tag':'foreground','depth':2,'attributes':[{'namespace':cb.ANDROID,'name':'drawable','kind':'reference','resource_id':'0x7F02000B'}]}]}}
        result=cb.launcher_paths(data,cb.xml(axml()),compiled)
        self.assertIn('res/foreground.png',result['paths']); self.assertEqual(result['adaptive_layer_references'][0]['layer'],'foreground')
