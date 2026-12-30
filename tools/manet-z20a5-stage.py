"""Package the verified E-drive bundle while historical artifacts migrate."""
import hashlib
from pathlib import Path
import runpy
import time
from datetime import datetime

root = Path(__file__).resolve().parents[1]
stage = Path('E:/ios-archive/z20a5-staging/out/z20a5-parts')
module = runpy.run_path(str(root/'tools/manet_var53c37z20a5_image.py'))
target = module['parts']
build = module['build']
sha = module['layout']['sha']
metal = 'e9050746e2a145b4392f66f14d52989b5a548ebe390619f38eb977167725319d'

def note(msg):
    with (root/'z20a5-offline-queue.log').open('a', encoding='utf8') as stream:
        print(datetime.now().isoformat(timespec='seconds'),msg,file=stream)

def copy(src,dst):
    if not dst.exists():
        with dst.open('xb') as f:
            f.write(src.read_bytes())
    if sha(src)!=sha(dst):
        raise ValueError(dst)

def pack():
    if sha(stage/'ManetMetal19')!=metal or module['metal_digest'](stage/'ManetMetal19.sha256')!=metal:
        raise ValueError('staged link mismatch')
    note('Building and reading back z20a5 APFS on E')
    module['pins'][module['layout']['bridge']]=('ManetMetal19',8,metal)
    for key,(name,kind,digest) in module['pins'].items():
        if name!='ManetMetal19':
            parent=target if name=='libmanetTurnip.dylib' else root/'out/z20a3-parts'
            if sha(parent/name)!=digest:
                raise ValueError(name)
            copy(parent/name,stage/name)
    build.__globals__['parts']=stage
    build()
    folder=build.__globals__['folder']
    digest=(folder/'verified.sha256').read_text().strip()
    if sha(folder/'system.apfs')!=digest:
        raise ValueError('readback')
    note('Image verified. Waiting for migration')
    while True:
        state=(root/'migration-20261227.log').read_text().splitlines()[-1]
        if ' DONE all three migrations verified ' in state:
            break
        if 'CHECK REQUIRED' in state:
            raise ValueError('migration')
        time.sleep(10)
    if target.resolve()!=Path('E:/ios-archive/manet-bringup-out/z20a5-parts'):
        raise ValueError('unexpected destination')
    for name in [p[0] for p in module['pins'].values()]+['ManetMetal19.sha256']:
        copy(stage/name,target/name)
    build.__globals__['parts']=target
    module['checked_inputs']()
    note(f'DONE offline image SHA256 {digest}. No device access.')

if __name__=='__main__':
    try:
        pack()
    except Exception as exc:
        note(f'STOP {exc}')
        raise
