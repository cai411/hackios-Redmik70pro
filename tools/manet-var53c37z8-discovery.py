"""Offline iOS arm64 link check for NativeMetal without the AIR shader compiler.

Uses the z6 iOS Rust library and unmodified NativeMetal IOKit transport. This
bundle is for dependency checks only, never installed or advertised to iOS.
Backboardd needs an arm64e build with a matching Rust ABI.
"""
import hashlib
from pathlib import Path
import runpy
import struct
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parents[1]
NM = ROOT / 'ref/NativeMetal-z6'
SDK = Path('D:/ios/work/sdk/iPhoneOS27.2.sdk')
OUT = ROOT / 'out/z8-discovery/arm64'
RUST = ROOT / 'out/z6-rust-parts/target/aarch64-apple-ios/release/libnative_metal_v2_ffi.a'
PIN = '13fdbead63070f54d7f0a95dfbbac80874fc1c81'
FLAGS = ['clang++','-target','arm64-apple-ios27.2','-isysroot',str(SDK)]

def audit(out):
    blob=out.read_bytes()
    if struct.unpack_from('<4I',blob)!=(0xfeedfacf,0x100000c,0,8):
        raise ValueError('expected thin arm64 Mach-O bundle')
    pages=runpy.run_path(str(ROOT/'tools/test_tramp_signature.py'))['checked_pages'](blob)
    offset=32
    for _ in range(struct.unpack_from('<I',blob,16)[0]):
        kind,size=struct.unpack_from('<II',blob,offset)
        if kind==2:
            sym,count,st,limit=struct.unpack_from('<4I',blob,offset+8)
            break
        offset+=size
    else:
        raise ValueError('missing symbol table')
    defined, imported = set(), set()
    for i in range(count):
        index,typ=struct.unpack_from('<IB',blob,sym+16*i)
        name=blob[st+index:blob.index(0,st+index,st+limit)].decode()
        (defined if typ & 0xe else imported).add(name)
    need={'_nm_v2_device_create','_nm_v2_device_get_info','_nm_v2_device_destroy',
          '_OBJC_CLASS_$_NativeAdrenoMetalDevice'}
    io={'_IOServiceOpen','_IOConnectCallStructMethod','_IOServiceClose'}
    if not need<=defined or not io<=imported or any(k.startswith('_nm_') for k in imported):
        raise ValueError((need-defined,io-imported,'verify IOKit transport and Rust linkage'))
    if b'NMV2MetalDevice' not in blob or b'NativeAdrenoMetal.publish' not in blob:
        raise ValueError('missing discovery class or marker check')
    print(out,len(blob),hashlib.sha256(blob).hexdigest())
    print('Signed pages',pages,'defined nm_v2 symbols',sum(k.startswith('_nm_v2_') for k in defined))
    print('Offline link only. No shader compiler, arm64e load or device test.')

def run():
    out = OUT/'NativeAdrenoMetal-discovery-only'
    if sys.argv[1:] == ['--audit-only']:
        return audit(out)
    if sys.argv[1:] not in ([], ['--link-only']):
        sys.exit('expected --link-only, --audit-only or no arguments')
    if sp.check_output(['git','-C',NM,'rev-parse','HEAD'],text=True).strip()!=PIN:
        raise ValueError('NativeMetal revision changed')
    if sp.check_output(['git','-C',NM,'status','--porcelain']):
        raise ValueError('NativeMetal source differs')
    if not RUST.is_file():
        raise FileNotFoundError(RUST)
    OUT.mkdir(parents=True,exist_ok=True)
    flags = FLAGS+['-std=c++20','-Oz','-fblocks','-c']
    for inc in ['schema/include','cpp/pm4-a740/include','cpp/compiler-shim/include',
                'cpp/air-to-nir/include','cpp/pm4-a740/third_party/mesa-registers/generated']:
        flags.extend(['-I', NM/inc])
    sources = [NM/'objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm',
               *sorted((NM/'cpp/pm4-a740/src').glob('*.cpp')),
               NM/'cpp/compiler-shim/src/compiler_shim.cpp']
    objects = []
    for src in sources:
        obj = OUT/(src.stem+'.o')
        objects.append(obj)
        if sys.argv[1:] == ['--link-only']:
            if not obj.is_file():
                raise FileNotFoundError(obj)
            continue
        print('compile',src.name,flush=True)
        with (OUT/(src.stem+'.log')).open('w') as log:
            arc = ['-fobjc-arc','-DNM_V2_NO_AIR_COMPILER=1'] if src.suffix=='.mm' else []
            sp.run(flags+arc+[src,'-o',obj],check=True,stderr=log)
    args = FLAGS+['-fuse-ld=lld','-nostdlib','-bundle','-Wl,-dead_strip','-Wl,-undefined,error',
                  '-Wl,-adhoc_codesign','-Wl,-fixup_chains','-Wl,-x',
                  '-F'+str(SDK/'System/Library/PrivateFrameworks'),
                  *objects,RUST,'-lSystem','-lc++','-lobjc']
    for fw in ['Foundation','CoreFoundation','Metal','QuartzCore','IOSurface','IOKit','OSLog']:
        args.extend(['-framework',fw])
    sp.run(args+['-Wl,-weak_framework,IOGPU','-o',out],check=True)
    audit(out)

if __name__=='__main__':
    run()
