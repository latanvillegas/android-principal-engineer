"""Bounded Android compiled resource evidence; no AssetManager emulation."""
import struct
from collections import defaultdict
from .common import require

MAX_BINARY = 32 * 1024 * 1024
MAX_ENTRIES = 20000
MAX_STRINGS = 100000
MAX_CHUNKS = 100000
COLORS = {28:'TYPE_INT_COLOR_ARGB8',29:'TYPE_INT_COLOR_RGB8',30:'TYPE_INT_COLOR_ARGB4',31:'TYPE_INT_COLOR_RGB4'}
REFS = {1:'reference',2:'attribute',7:'dynamic-reference',8:'dynamic-attribute'}
ANDROID = 'http://schemas.android.com/apk/res/android'


def unpack(fmt, data, offset, end):
    fmt = '<'+fmt
    require(0 <= offset <= end-struct.calcsize(fmt) and end <= len(data), 'Truncated binary field')
    return struct.unpack_from(fmt,data,offset)


def chunk(data, start, end):
    kind, header, size = unpack('HHI',data,start,end)
    require(8 <= header <= size <= end-start and size%4==0 and header%4==0,'Invalid binary chunk')
    return kind,start+header,start+size


def children(data,start,end):
    count=0
    while start<end:
        kind,body,stop=chunk(data,start,end)
        count+=1
        require(count<=MAX_CHUNKS,'Chunk budget exceeded')
        yield kind,start,body,stop
        start=stop


def root(data,expected):
    require(isinstance(data,bytes) and 8<=len(data)<=MAX_BINARY,'Binary byte budget exceeded')
    kind,body,end=chunk(data,0,len(data))
    require(kind==expected and end==len(data),'Unexpected binary root')
    return body,end


class Pool:
    def __init__(self,data,start,body,end):
        require(body-start>=28,'Invalid string pool header')
        count,styles,flags,offset,style_offset=unpack('IIIII',data,start+8,body)
        require(count<=MAX_STRINGS and styles<=MAX_STRINGS,'String count budget exceeded')
        require(body+4*(count+styles)<=start+offset<=end,'Invalid string pool offsets')
        limit=start+style_offset if style_offset else end
        require(start+offset<=limit<=end,'Invalid string data end')
        self.data,self.body,self.start,self.end,self.count,self.utf8=data,body,start+offset,limit,count,bool(flags&256)
        self.cache={}
        self.bytes=0
        self.returned_bytes=0

    def get(self,index):
        if index==0xffffffff: return None
        require(0<=index<self.count,'Invalid string index')
        if index in self.cache:
            value=self.cache[index]
            self.returned_bytes+=len(value.encode("utf-8"))
            require(self.returned_bytes<=8*1024*1024,"Referenced string budget exceeded")
            return value
        data=self.data; p=self.start+unpack('I',data,self.body+index*4,self.start)[0]
        require(self.start<=p<self.end,'Invalid string offset')
        def length8(p):
            a,=unpack('B',data,p,self.end)
            if a&128: return ((a&127)<<8)|unpack('B',data,p+1,self.end)[0],p+2
            return a,p+1
        if self.utf8:
            units,p=length8(p); n,p=length8(p); width=1; encoding='utf-8'
        else:
            units,=unpack('H',data,p,self.end); p+=2
            if units&0x8000:
                units=((units&0x7fff)<<16)|unpack('H',data,p,self.end)[0]; p+=2
            n=units*2; width=2; encoding='utf-16-le'
        require(n<=4096 and p+n+width<=self.end and data[p+n:p+n+width]==b'\0'*width,'Invalid string extent')
        value=data[p:p+n].decode(encoding)
        require(len(value.encode('utf-16-le'))//2==units,'String length mismatch')
        self.bytes+=n
        require(self.bytes<=8*1024*1024,'Decoded string budget exceeded')
        self.cache[index]=value
        self.returned_bytes+=len(value.encode("utf-8"))
        require(self.returned_bytes<=8*1024*1024,"Referenced string budget exceeded")
        return value


def typed(kind,data,pool=None):
    out={'type':kind,'data':f'0x{data:08X}'}
    if kind in COLORS:
        # AAPT2 already expands short literals into 8-bit components.
        out.update(kind=COLORS[kind],argb=f'#{(data|0xff000000 if kind in (29,31) else data):08X}')
    elif kind in REFS: out.update(kind=REFS[kind],resource_id=f'0x{data:08X}')
    elif kind==3: out.update(kind='string',text=pool.get(data) if pool is not None else None)
    else: out['kind']='other-typed-value'
    return out


def value(data,p,end,pool):
    size,res,kind,n=unpack('HBBI',data,p,end)
    require(size==8 and res==0,'Unsupported Res_value encoding')
    return typed(kind,n,pool)


def table(data):
    body,end=root(data,2)
    require(body>=12,'Invalid resource table header')
    expected,=unpack('I',data,8,body)
    packages=0; global_pool=None; entries=[]; unsupported=set(); work=0
    for kind,p,b,e in children(data,body,end):
        if kind==1:
            require(global_pool is None,'Duplicate global string pool')
            global_pool=Pool(data,p,b,e)
        elif kind==0x200:
            packages+=1
            require(packages<=32,'Package count budget exceeded')
            require(global_pool is not None and b-p>=284,'Invalid package header')
            pkg,=unpack('I',data,p+8,b)
            require(0<=pkg<=255,'Invalid package ID')
            name=data[p+12:p+268].decode('utf-16-le').split('\0',1)[0]
            typeoff=unpack('I',data,p+268,b)[0]
            keyoff=unpack('I',data,p+276,b)[0]
            shift=unpack('I',data,p+284,b)[0] if b-p>=288 else 0
            pools=[]
            for off in (typeoff,keyoff):
                require(b<=p+off<e,'Missing package string pool')
                k,s,t=chunk(data,p+off,e); require(k==1,'Expected package string pool')
                pools.append(Pool(data,p+off,s,t))
            types,keys=pools
            for k,q,h,z in children(data,b,e):
                if k!=0x201:
                    if k not in (1,0x202): unsupported.add(f'0x{k:04X}')
                    continue
                require(h-q>=24,'Invalid type header')
                tid,flags,res,count,start=unpack('BBHII',data,q+8,h)
                config_size,=unpack('I',data,q+20,h)
                require(4<=config_size<=min(h-q-20,256) and 1<=tid and tid+shift<=255 and count<=65536 and flags in (0,1,2),'Invalid type/config encoding')
                config=data[q+20:q+20+config_size].hex()
                width=2 if flags==2 else 4
                require(h+count*width<=q+start<=z,'Invalid entry offset array')
                typename=types.get(tid-1)
                work+=count; require(work<=MAX_ENTRIES,'Resource entry scan budget exceeded')
                last=-1
                for j in range(count):
                    if flags==1:
                        idx,off=unpack('HH',data,h+j*4,q+start)
                        require(idx>last,'Invalid sparse ordering'); last=idx; off*=4
                    else:
                        idx=j; off=unpack('H' if width==2 else 'I',data,h+j*width,q+start)[0]
                        if off==(0xffff if width==2 else 0xffffffff): continue
                        if width==2: off*=4
                    pos=q+start+off
                    require(off%4==0,'Unaligned resource entry')
                    size,ef,key=unpack('HHI',data,pos,z)
                    rid=f'0x{(pkg<<24)|((tid+shift)<<16)|idx:08X}'
                    compact=bool(ef&8); complex_=bool(ef&1)
                    require(not (compact and complex_),'Invalid compact complex entry')
                    row={'id':rid,'package':name,'type_name':typename,'name':keys.get(size if compact else key),'config_hex':config}
                    if compact: row['value']=typed(ef>>8,key,global_pool)
                    else:
                        require(8<=size<=z-pos,'Invalid resource entry size')
                        if complex_:
                            require(size>=16,'Invalid map entry header')
                            parent,n=unpack('II',data,pos+8,pos+size)
                            work+=n; require(work<=MAX_ENTRIES and pos+size+n*12<=z,'Map budget or extent exceeded')
                            row.update(parent=f'0x{parent:08X}',items=[{'attribute_id':f'0x{unpack("I",data,pos+size+i*12,z)[0]:08X}',**value(data,pos+size+i*12+4,z,global_pool)} for i in range(n)])
                        else: row['value']=value(data,pos+size,z,global_pool)
                    entries.append(row)
        else: unsupported.add(f'0x{kind:04X}')
    require(packages==expected and global_pool is not None,'Resource table package count mismatch')
    return {'entries':entries,'unsupported_chunks':sorted(unsupported),'package_count':packages,'status':'PARTIAL' if unsupported else 'STATIC_PARSED'}


def xml(data):
    body,end=root(data,3); pool=None; stack=[]; nodes=[]; unsupported=set(); attr_count=0; seen_root=False
    for k,p,b,e in children(data,body,end):
        if k==1:
            require(pool is None,'Duplicate XML string pool'); pool=Pool(data,p,b,e); continue
        if k==0x180: continue
        if k in (0x100,0x101,0x104): continue  # Namespace and text not needed for typed attributes.
        if k not in (0x102,0x103): unsupported.add(f'0x{k:04X}'); continue
        require(pool is not None and b-p>=16,'Invalid XML node header')
        ns,n=unpack('II',data,b,e); tag=pool.get(n); namespace=pool.get(ns)
        require(tag is not None,'Missing XML node name')
        if k==0x103:
            require(stack and stack[-1]==(namespace,tag),'Mismatched XML end node'); stack.pop(); continue
        require(stack or not seen_root,'Multiple XML roots'); seen_root=True
        start,size,count=unpack('HHH',data,b+8,e)
        require(start>=20 and size>=20 and b+start+size*count<=e,'Invalid XML attribute array')
        attr_count+=count; require(attr_count<=MAX_ENTRIES and len(stack)<64,'XML attribute/depth budget exceeded')
        attrs=[]; names=set()
        for i in range(count):
            a=b+start+i*size; ans,an,raw=unpack('III',data,a,e)
            aname=pool.get(an); ansname=pool.get(ans)
            require(aname is not None and (ansname,aname) not in names,'Duplicate or invalid XML attribute'); names.add((ansname,aname))
            attrs.append({'name':aname,'namespace':ansname,'raw':pool.get(raw),**value(data,a+12,a+size,pool)})
        stack.append((namespace,tag)); nodes.append({'tag':tag,'depth':len(stack),'attributes':attrs})
        require(len(nodes)<=MAX_ENTRIES,'XML node budget exceeded')
    require(seen_root and not stack,'Unclosed or missing XML root')
    return {'nodes':nodes,'unsupported_chunks':sorted(unsupported),'status':'PARTIAL' if unsupported else 'STATIC_PARSED'}


def launcher_paths(resources,manifest,compiled_xml=None):
    """All static variants, no claim of selected configuration or runtime launcher."""
    index=defaultdict(list)
    for row in resources['entries']: index[row['id']].append(row)
    require(manifest['nodes'] and manifest['nodes'][0]['tag']=='manifest','Expected Android manifest root')
    refs=[]; paths=set(); unresolved=set(); visited=set(); layers=[]
    for node in manifest['nodes']:
        if node['tag'] not in ('application','activity','activity-alias'): continue
        for attr in node['attributes']:
            if attr['namespace']==ANDROID and attr['name'] in ('icon','roundIcon') and attr['kind']=='reference': refs.append(attr['resource_id'])
    def walk(rid,chain):
        if rid in chain or len(chain)>=32: unresolved.add(rid); return
        if rid in visited: return
        visited.add(rid)
        if rid not in index: unresolved.add(rid)
        for row in index[rid]:
            v=row.get('value',{})
            if v.get('kind')=='reference': walk(v['resource_id'],chain+(rid,))
            elif v.get('kind')=='string' and isinstance(v.get('text'),str) and v['text'].startswith('res/'):
                path=v['text']; paths.add(path)
                nodes=(compiled_xml or {}).get(path,{}).get('nodes',[])
                if nodes and nodes[0]['tag']=='adaptive-icon':
                    for node in nodes[1:]:
                        if node['depth']!=2 or node['tag'] not in ('foreground','background','monochrome'): continue
                        for attr in node['attributes']:
                            if attr['namespace']==ANDROID and attr['name']=='drawable' and attr['kind']=='reference':
                                layers.append({'path':path,'layer':node['tag'],'id':attr['resource_id']})
                                walk(attr['resource_id'],chain+(rid,))
            elif v.get('kind') not in COLORS.values(): unresolved.add(rid)
    for rid in refs: walk(rid,())
    return {'declared_ids':sorted(set(refs)),'paths':sorted(paths),'unresolved_ids':sorted(unresolved),'adaptive_layer_references':layers,'note':'Manifest icon declarations, including activities; not proof of launcher selection or adaptive layer composition.'}
