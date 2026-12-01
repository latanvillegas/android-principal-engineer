"""Deterministic offline raster export with source preservation and output verification."""
from pathlib import Path
import warnings
from .common import require, digest, json_text, write_new, identifier


def batch(root, spec, destination):
    from PIL import Image, ImageOps
    root = Path(root).resolve()
    dest = Path(destination)
    require(root.is_dir() and not dest.resolve().is_relative_to(root), 'Use a separate output directory outside the source')
    require(isinstance(spec,list) and 1<=len(spec)<=100,'Expected 1-100 export items')
    planned, seen = [], set()
    total_pixels=0
    for item in spec:
        relative = Path(item['source'])
        require(not relative.is_absolute() and '..' not in relative.parts,'Invalid source path')
        src = root/relative
        require(not any(p.is_symlink() for p in [src,*[x for x in src.parents if x!=root and x.is_relative_to(root)]]), 'Symlink source forbidden')
        require(src.is_file() and src.resolve().is_relative_to(root) and src.stat().st_size<=32*1024*1024,'Invalid source')
        name = identifier(item['name'])
        fmt = item['format'].upper()
        require(fmt in ('PNG','WEBP'),'Only PNG and WebP are supported')
        w,h = item['width'],item['height']
        require(type(w) is int and type(h) is int and 1<=w<=4096 and 1<=h<=4096,'Invalid output dimensions')
        total_pixels+=w*h
        require(total_pixels<=100_000_000,'Output pixel budget exceeded')
        mode=item.get('fit','contain')
        require(mode in ('contain','cover'),'Invalid fit')
        filename=name+'.'+fmt.lower()
        require(filename.casefold() not in seen,'Duplicate output')
        seen.add(filename.casefold()); planned.append((src,relative,filename,fmt,w,h,mode))
    dest.mkdir()
    records=[]
    for src,relative,name,fmt,w,h,mode in planned:
        raw=src.read_bytes()
        require(len(raw)<=32*1024*1024,'Source byte budget exceeded')
        from io import BytesIO
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as img:
                require(img.width*img.height<=24_000_000 and getattr(img,'n_frames',1)==1,'Invalid source pixel/frame budget')
                image=ImageOps.exif_transpose(img).convert('RGBA')
                if mode=='cover':
                    result=ImageOps.fit(image,(w,h),Image.Resampling.LANCZOS)
                else:
                    scaled=ImageOps.contain(image,(w,h),Image.Resampling.LANCZOS)
                    result=Image.new('RGBA',(w,h),(0,0,0,0)); result.alpha_composite(scaled,((w-scaled.width)//2,(h-scaled.height)//2))
                output=dest/name
                with output.open('xb') as handle:
                    result.save(handle,format=fmt,**({'lossless':True,'exact':True} if fmt=='WEBP' else {'optimize':True}))
                with Image.open(output) as check:
                    check.load()
                    require(check.size==(w,h) and check.format==fmt,'Export verification failed')
                records.append({'source':relative.as_posix(),'source_sha256':digest(raw),'output':name,
                                'sha256':digest(output.read_bytes()),'width':w,'height':h,'format':fmt,
                                'bytes':output.stat().st_size,'fit':mode})
    report={'status':'EXPORT_VERIFIED','items':records,'note':'Verified flat raster geometry, format and bytes; no editable PSD, semantic retouch or visual approval implied.'}
    write_new(dest/'asset-manifest.json',json_text(report))
    return report
