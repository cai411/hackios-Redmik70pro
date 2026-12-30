"""Build and verify z9 against local NativeMetal and Kali's ld64-609.

First run manet-var53c37z9-rust.py. The isolated LLVM developer archive is
mingw-w64-ucrt-x86_64-llvm-23.1.6-2-any.pkg.tar.zst under the name below.
The compiler is the existing UCRT64 clang. Never relabel an arm64 binary.
"""
import argparse
import hashlib
from pathlib import Path
import runpy
import subprocess as sp
import tarfile
import tempfile

from manet_var53c37z9_image import ROOT, PARTS, PINS, checked_inputs

cfg=runpy.run_path(str(ROOT/'tools/manet-var53c37z9-rust.py'))
NM=cfg['NM']
SDK=cfg['SDK']
INJECT=ROOT/'tmp/libsrc/inject26.var53c37z8-ready.c'
LLVM='bbe64d415c9f609d6dc2f4702e2cea0f17d494a0a178589ea874fdfe1db39a64'
EXPORTS=['_OBJC_CLASS_$_NativeAdrenoMetalDevice','_OBJC_METACLASS_$_NativeAdrenoMetalDevice',
         '_nm_v2_device_create','_nm_v2_device_get_info','_nm_v2_device_destroy']


def run(*args):
    sp.run(args,check=True,cwd=ROOT)


def rust(work):
    archive=PARTS/'llvm-23.1.6-2.tar.zst'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=LLVM:
        raise ValueError('Wrong LLVM package')
    with tarfile.open(archive,'r|*') as tf:
        for member in tf:
            if member.isfile() and member.name.startswith(('ucrt64/include/','ucrt64/lib/')):
                tf.extract(member,work,filter='data')
    libs=('BitWriter Analysis ProfileData IRReader AsmParser BitReader Core Remarks BitstreamReader '
          'BinaryFormat TargetParser Support Demangle Object MC MCParser TextAPI DebugInfoDWARFLowLevel '
          'DebugInfoDWARF').split()
    pac=work/'pac.exe'
    run('clang++','-static','-std=c++20','-O2','-fno-rtti','-I',work/'ucrt64/include',
        NM/'tools/rust_arm64e_pac.cpp','-L',work/'ucrt64/lib','-Wl,--start-group',
        *['-lLLVM'+n for n in libs],'-Wl,--end-group','-lzstd','-lz','-lpsapi',
        '-lshell32','-lole32','-luuid','-ladvapi32','-lws2_32','-lntdll','-o',pac)
    release=PARTS/'target/arm64e-apple-ios/release'
    lib=(release/'libnative_metal_v2_ffi.a').read_bytes()
    [bc]=[a.with_name(a.stem[3:]+'.bc') for a in release.rglob('libnative_metal_v2_ffi-*.a')
          if a.read_bytes()==lib]
    run(pac,bc,work/'native.pac.bc')
    run('clang','-target','arm64e-apple-ios27.2','-isysroot',SDK,'-Oz','-c',
        work/'native.pac.bc','-o',work/'native.pac.o')


def build(work):
    if sp.check_output(['git','-C',NM,'rev-parse','HEAD'],text=True).strip()!='13fdbead63070f54d7f0a95dfbbac80874fc1c81' or sp.check_output(['git','-C',NM,'status','--porcelain']):
        raise ValueError('NativeMetal checkout changed')
    if hashlib.sha256(INJECT.read_bytes()).hexdigest()!='4fea8ec4fe5696860a4b5748a6168a2e1f3ded09932ff05e6b2d718e564211a4':
        raise ValueError('Original z8 injection changed')
    rust(work)
    opts=['-target','arm64e-apple-ios27.2','-isysroot',SDK,'-fblocks','-Oz','-c']
    inc=NM/'objc/NativeAdrenoMetalV2'
    flags=[]
    for folder in ['schema/include','cpp/pm4-a740/include','cpp/compiler-shim/include',
                   'cpp/air-to-nir/include','cpp/pm4-a740/third_party/mesa-registers/generated']:
        flags+=['-I',NM/folder]
    for src in [inc/'NativeAdrenoMetalV2.mm',*sorted((NM/'cpp/pm4-a740/src').glob('*.cpp')),
                NM/'cpp/compiler-shim/src/compiler_shim.cpp']:
        arc=['-fobjc-arc','-DNM_V2_NO_AIR_COMPILER=1'] if src.suffix=='.mm' else []
        run('clang++',*opts,'-std=c++20',*flags,*arc,src,'-o',work/(src.stem+'.o'))
    run('clang',*opts,'-I',INJECT.parent,INJECT,'-o',work/'z8-inject.o')
    run('clang',*opts,'-I',inc,'-fobjc-arc',ROOT/'tools/manet-var53c37z9.m','-o',work/'z9-probe.o')
    (work/'z9.exports').write_text('\n'.join(EXPORTS)+'\n',encoding='ascii')
    link=['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd "$1"
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
ld=$HOME/manet-build/theos/toolchain/linux/iphone/bin/ld
opts=(-arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -fixup_chains -adhoc_codesign
      -x -undefined error -F"$sdk/System/Library/PrivateFrameworks")
"$ld" "${opts[@]}" -exported_symbols_list z9.exports -bundle -dead_strip -o NativeAdrenoMetal-slim \
  NativeAdrenoMetalV2.o compiler_shim.o descriptors_a740.o emitter.o gmem_a740.o ib_writer.o \
  sysmem_3d.o ubwc_a740.o native.pac.o -lSystem -lc++ -lobjc -framework Foundation \
  -framework CoreFoundation -framework Metal -framework QuartzCore -framework IOSurface \
  -framework IOKit -framework OSLog -weak_framework IOGPU
"$ld" "${opts[@]}" -dylib -install_name /hakios/lib/libhakios26.dylib -o libhakios26.dylib \
  z8-inject.o z9-probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
  -framework IOMobileFramebuffer -framework IOSurface -framework IOKit
''','z9',work.relative_to(ROOT).as_posix()]
    run(*link)
    for name,_,sha in PINS.values():
        blob=(work/name).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=sha:
            raise ValueError('Rebuild differs from z9: '+name+' '+hashlib.sha256(blob).hexdigest())
    for name,_,sha in PINS.values():
        if not (PARTS/name).exists():
            with (PARTS/name).open('xb') as out:
                out.write((work/name).read_bytes())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit-only',action='store_true')
    if not parser.parse_args().audit_only:
        with tempfile.TemporaryDirectory(dir=PARTS) as temp:
            build(Path(temp))
    checked_inputs()
