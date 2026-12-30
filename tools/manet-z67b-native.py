"""Build separate, jointly owned display and graphics connections for manet."""
from pathlib import Path
import hashlib, runpy, shutil

tools=Path(__file__).resolve().parent
parent=runpy.run_path(str(tools/'manet-z67-native.py'))
old=parent['stage']
stage=old.with_name('z67b-native')
src=stage/'src'
mm='objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm'
ffi='rust/native-metal-v2-ffi/src/lib.rs'

def inputs():
    def read(rel,sha):
        blob=(old/'src'/rel).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=sha:
            raise ValueError('unexpected input '+rel)
        return blob
    objc=read(mm,'e19ddeea8e0a416f6c95359e3f6b6575c0df258ebd16df65acf45f91e8cd05fd')
    rust=read(ffi,'1d1c62ba43405e99bb0709bfa7bb0cd6425c4cfb2071ff81a5384a423c44a3c4')
    def once(a,b):
        nonlocal objc
        if objc.count(a)!=1: raise ValueError(a)
        objc=objc.replace(a,b)
    decl=b'@interface NMV2BackendBox : NSObject {'
    once(decl,b'extern "C" int32_t manet_z67_pair(uint32_t,NmV2Device **,NmV2Device **);\n'+decl)
    a=objc.index(b'    NmV2Device *_dev;',objc.index(decl))
    objc=objc[:a]+b'    NmV2Device *_manetDisplay;\n'+objc[a:]
    once(b'nm_v2_device_create((uint32_t)port, &_dev) != NM_V2_OK || !_dev',
         b'manet_z67_pair((uint32_t)port, &_manetDisplay, &_dev) != NM_V2_OK || !_manetDisplay || !_dev')
    release=b'        nm_v2_device_destroy(_dev);'
    once(release,release+b'\n        nm_v2_device_destroy(_manetDisplay);\n        _manetDisplay = nullptr;')
    once(b'    if (!state || !state->_dev) return 0;\n    uint32_t stats[4]',
         b'    if (!state || !state->_dev || !state->_backendBox) return 0;\n'
         b'    NmV2Device *display = state->_backendBox->_manetDisplay;\n'
         b'    if (!display || display == state->_dev) return 0;\n    uint32_t stats[4]')
    once(b'manet_z16_step(state->_dev,',b'manet_z16_step(display,')
    return {mm:objc,ffi:rust+b'\n'+(tools/'manet-z67b-pair.rs').read_bytes()}

if __name__=='__main__':
    if (stage/'NativeAdrenoMetal').exists(): raise FileExistsError(stage)
    parts=inputs()
    if not src.exists():
        for sub in ['rust','schema']:
            shutil.copytree(old/'src'/sub,stage/'staging'/sub,dirs_exist_ok=True)
        for rel in ['Cargo.lock','Cargo.toml']:
            shutil.copyfile(old/'src'/rel,stage/'staging'/rel)
        (stage/'staging').rename(src)
    for rel,data in parts.items():
        path=src/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.read_bytes() not in (data,(old/'src'/rel).read_bytes()):
            raise ValueError('local edits '+rel)
        path.write_bytes(data)
        print(rel,hashlib.sha256(data).hexdigest(),flush=True)
    shutil.copyfile(old/'symbols',stage/'symbols')
    build=parent['build']
    build.__globals__.update(src=src,stage=stage)
    build()
