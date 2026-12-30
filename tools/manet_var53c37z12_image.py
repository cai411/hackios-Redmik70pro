"""Build the corrected z12 from the exact z9 image, changing one plain extent."""
from pathlib import Path
import hashlib
import runpy
import subprocess as sp

old = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z9_image.py')))
ROOT, LIB, PARTS = (old[k] for k in ('ROOT','LIB','PARTS'))
BASE = old['OUT']/'system.apfs'
BASE_HASH = 'b22d5331a343835540632d840762e1a113fec79a0fb450c81fda329c19608a69'
OUT = ROOT/'tmp/var53c37z12'
PROBE = ROOT/'out/z12-parts/libhakios26.dylib'
SHA = '80069a40e12427e83747d1c81a35105f3cf49393843bf8a7469e5745a515ab43'


def checked_inputs(probe=PROBE, digest=SHA):
    expected=old['checked_inputs']()
    lib=probe.read_bytes()
    if (b'manet-z12u:' not in lib or lib[:16]!=expected[LIB][:16] or
            hashlib.sha256(lib).hexdigest()!=digest):
        raise ValueError('z12 ABI or hash mismatch')
    for key in ('MARKER','PLUGIN'):
        if ('/hakios/'+old[key]).encode()+b'\0' not in lib:
            raise ValueError('Missing mount-aware path for '+key)
    pages=runpy.run_path(str(ROOT/'tools/test_tramp_signature.py'))['checked_pages'](lib)
    print('z12 mount-aware library',len(lib),pages,'signed pages',flush=True)
    expected[LIB]=lib
    return expected


def compile_probe(probe=PROBE, flags=()):
    if probe.exists():
        raise FileExistsError(probe)
    if hashlib.sha256((PARTS/'inject.o').read_bytes()).hexdigest()!='12f90e02f10a40571041169b7f3032bc005353013ef5190898ea39b41a1892b8':
        raise ValueError('Changed z9 injection')
    probe.parent.mkdir(exist_ok=True)
    if (probe.parent/'probe.o').exists():raise FileExistsError('probe.o')
    sp.run(['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk',
            '-fblocks','-Oz','-c','-I','ref/NativeMetal-z6/objc/NativeAdrenoMetalV2','-fobjc-arc',
            '-DMANET_Z9A','-DMANET_Z10','-DMANET_Z11','-DMANET_Z12',*flags,'-I','D:/ios/work/ref-adreno740','tools/manet-var53c37z9.m','-o',probe.parent/'probe.o'],cwd=ROOT,check=True)
    sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
  -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
  -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o "$1"/libhakios26.dylib \
  out/z9-parts/inject.o "$1"/probe.o -lSystem -lobjc -framework Foundation \
  -framework CoreFoundation -framework IOMobileFramebuffer -framework IOSurface -framework IOKit
''','ld',probe.parent.relative_to(ROOT).as_posix()],cwd=ROOT,check=True)


def build():
    if not PROBE.exists():
        compile_probe()
    expected=checked_inputs()
    write_image(expected, OUT)


def write_image(expected, output_dir):
    oldlib=old['checked_inputs']()[LIB]
    files=old['builder']['image_files']
    apfs=old['apfs']
    files(BASE,[])
    archive=apfs.Container(str(BASE))
    try:
        volume=apfs.pick_volume(archive,None)
        inode=volume.inode(volume.lookup('/'+LIB)[0])
        [(logical,length,block)]=volume.extents(inode.private_id)
        if logical or not block or inode.xattrs or length<len(expected[LIB]) or inode.contents()!=oldlib:
            raise ValueError('Not the z9 probe extent')
        pos=archive.block_size*block
        resize=runpy.run_path(str(ROOT/'tools/manet-display.py'))['resized_inode']
        meta,page=resize(volume,inode,len(expected[LIB]),old['builder'])
        if meta+len(page)>pos:raise ValueError('Unexpected metadata layout')
        oldlib=oldlib.ljust(len(expected[LIB]),b'\0')
    finally:
        archive.close()
    output_dir.mkdir(exist_ok=True)
    target=output_dir/'system.apfs'
    partial=output_dir/'building.apfs'
    if target.exists() or (output_dir/'verified.sha256').exists():
        raise FileExistsError(target)
    sha,output=hashlib.sha256(),hashlib.sha256()
    print('Replacing z9 probe at byte',pos,flush=True)
    with BASE.open('rb') as src,partial.open('xb') as dst:
        while src.tell()<old['SIZE']:
            offset=src.tell()
            data=src.read(16<<20)
            if not data:
                raise EOFError('Short source')
            sha.update(data)
            if offset<=meta<offset+len(data):
                if meta+len(page)>offset+len(data):raise ValueError('Split metadata')
                data=data[:meta-offset]+page+data[meta-offset+len(page):]
            begin,end=max(offset,pos),min(offset+len(data),pos+len(oldlib))
            if begin<end:
                if data[begin-offset:end-offset]!=oldlib[begin-pos:end-pos]:
                    raise ValueError('Source mismatch')
                data=data[:begin-offset]+expected[LIB][begin-pos:end-pos]+data[end-offset:]
            dst.write(data)
            output.update(data)
        if src.tell()!=old['SIZE'] or sha.hexdigest()!=BASE_HASH:
            raise ValueError('z9 image changed')
    if files(partial,expected)!=expected:
        raise ValueError('z12 bundle readback')
    partial.rename(target)
    with (output_dir/'verified.sha256').open('x') as f:
        f.write(output.hexdigest()+'\n')
    print(target,output.hexdigest(),'readback OK')


if __name__=='__main__':
    build()
