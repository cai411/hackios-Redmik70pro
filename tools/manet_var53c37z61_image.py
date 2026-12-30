"""Build the separate z61 volume. Keep the z20a7 bridge, ICD and plugin."""
from pathlib import Path
import runpy

tools=Path(__file__).resolve().parent
a=runpy.run_path(str(tools/'manet_var53c37z21a_image.py'))
base=a['base']
root=base['root']
client=runpy.run_path(str(tools/'manet-z61-user.py'))
parts=client['stage']
pins=dict(a['pins'])
pins[base['lib']]=('libhakios26.dylib',6,client['library_pin'])
build=base['build']
checked_inputs=base['checked_inputs']
build.__globals__.update(parts=parts,folder=root/'tmp/var53c37z61',pins=pins)

if __name__=='__main__':
    client['base']['pinned'](client['library'],client['library_pin'])
    for key in (base['bridge'],base['turnip'],base['layout']['PLUGIN']):
        name,_,digest=pins[key]
        data=client['base']['pinned'](a['parts']/name,digest)
        dst=parts/name
        if not dst.exists():
            with dst.open('xb') as f:f.write(data)
        client['base']['pinned'](dst,digest)
    import hashlib,time
    start=time.monotonic()
    g=build.__globals__
    previous=root/'tmp/var53c37z60/system.apfs'
    source_digest='aa33272a90942cf6bfe5ba55053f25786dfea434f9c2fc160f5ad8bb54d8e87d'
    target=g['folder']
    inputs=checked_inputs()
    old=g['files'](previous,inputs)
    key=g['lib']
    if len(old[key])!=len(inputs[key]) or any(old[k]!=inputs[k] for k in inputs if k!=key):
        build()
        raise SystemExit()
    a=g['apfs'].Container(str(previous))
    try:
        v=g['apfs'].pick_volume(a,None)
        inode=v.inode(v.lookup('/'+key)[0])
        if inode.decmpfs is not None:raise ValueError('compressed library')
        (logical,length,block),=list(v.extents(inode.private_id))
        pos=block*a.block_size
        if logical or not block or length<len(old[key]):raise ValueError('bad extent')
    finally:a.close()
    target.mkdir(exist_ok=False)
    partial=target/'building.apfs'
    before=hashlib.sha256()
    after=hashlib.sha256()
    stop=pos+len(old[key])
    with previous.open('rb') as src,partial.open('xb') as dst:
        src.seek(pos)
        if src.read(len(old[key]))!=old[key]:raise ValueError('source extent')
        src.seek(0)
        while True:
            at=src.tell()
            data=src.read(128<<20)
            if not data:break
            before.update(data)
            lo=max(at,pos);hi=min(at+len(data),stop)
            if hi>lo:data=data[:lo-at]+inputs[key][lo-pos:hi-pos]+data[hi-at:]
            dst.write(data);after.update(data)
    if before.hexdigest()!=source_digest:raise ValueError('unexpected base')
    print('verified base and same-size library replacement',time.monotonic()-start,flush=True)
    if g['files'](partial,inputs)!=inputs or g['sha'](partial)!=after.hexdigest():
        raise ValueError('full readback')
    digest=after.hexdigest()
    partial.rename(target/'system.apfs')
    (target/'verified.sha256').write_bytes((digest+chr(10)).encode())
    print('same-layout full readback seconds',round(time.monotonic()-start,2),'sha256',digest,flush=True)
