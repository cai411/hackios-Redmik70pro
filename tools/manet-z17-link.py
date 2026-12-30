"""Relink the Darwin ICD and z16f1 client with a private, late Vulkan smoke test."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp
import sys, shlex
from test_tramp_signature import checked_pages

repo=Path(__file__).resolve().parents[1]
tools=repo/'tools'
here=Path.cwd()
out=repo/'out/z17-parts'
out.mkdir(exist_ok=True)
sdk=here.parent/'iPhoneOS27.2.sdk'
ld=here.parent/'theos/toolchain/linux/iphone/bin/ld'
old=repo/'out/z16f1-parts'
target='src/freedreno/vulkan/libvulkan_freedreno.dylib'
icd='libmanetTurnip.dylib'
lib='libhakios26.dylib'

def pin(f, expected):
    data=f.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f)
    return data

def write(name,data):
    path=out/name
    if not path.exists():
        with path.open('xb') as f:
            f.write(data)
    if path.read_bytes()!=data:
        raise ValueError('keep prior output '+name)

def report(path):
    data=path.read_bytes()
    print(path.name,len(data),sha256(data).hexdigest(),checked_pages(data),'pages',flush=True)
    nm=sp.check_output(['llvm-nm-21','-m',path],text=True)
    unresolved=[s for s in nm.splitlines() if 'dynamically looked up' in s]
    if any('weak external' not in s for s in unresolved):
        raise ValueError([s for s in unresolved if 'weak external' not in s][:8])
    print('weak imports without ordinal',len(unresolved),'strong',0)
    if path.name==icd:
        syms=sp.check_output(['llvm-nm-21','-gU',path],text=True)
        for name in ['vk_icdGetInstanceProcAddr','vkGetInstanceProcAddr','manet_z17_stats']:
            if not any(s.endswith(' T _'+name) for s in syms.splitlines()):
                raise ValueError(name)
    write(path.name,data)

def driver():
    line=sp.check_output(['ninja','-C','ios','-t','commands',target],text=True).splitlines()[-1]
    cmd=shlex.split(line)
    if cmd[:3]!=['clang++-21','-o',target] or cmd.count('-Wl,-install_name,@rpath/libvulkan_freedreno.dylib')!=1:
        raise ValueError('unexpected link command')
    cmd[2]=str(here/icd)
    cmd[cmd.index('-Wl,-install_name,@rpath/libvulkan_freedreno.dylib')]='-Wl,-install_name,/hakios/hakios/'+icd
    cmd+=['-Wl,-adhoc_codesign,-x,-dead_strip,-fixup_chains']
    sp.run(cmd,cwd='ios',check=True)
    report(here/icd)
    write('profile.json',(here/'profile.json').read_bytes())

def client():
    for file,hash in [
        ('display.o','12b8e6bb9b959e1d0a37cda95a9d03eb0c9fc082ffc59e74f7d7cebf0c053069'),
        ('pixels.o','8659669c7f7b9f382bd8638ca856cb0fce1440d73d3fc843aebeb1335fa170bb'),
        ('probe.o','bb80a96e0abe7f81fab57ed1a122da8bd246c0655744ec2502038801c0c117e4'),
        ('NativeAdrenoMetal-slim','6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2')]:
        data=pin(old/file,hash)
        if file.endswith('slim'):
            write(file,data)
    # Wrap z6_probe, keeping the complete original native path unchanged.
    source=pin(tools/'manet-z16f1-probe.m','da1732c66db42ceae19e0cea2e78ebedbcc103264c68e0acc67b2f212c61ea73')
    if source.count(b'void z6_probe(Log log)')!=1:
        raise ValueError('unexpected z16f1 probe')
    (here/'probe.m').write_bytes(source.replace(b'void z6_probe(Log log)',b'static void prior_probe(Log log)')+
        b'\nextern void z17_probe(Log);\nvoid z6_probe(Log log){ prior_probe(log); z17_probe(log); }\n')
    flags=['clang-21','-target','arm64e-apple-ios27.2','-isysroot',sdk,'-fblocks','-Oz','-c','-I',tools,
           '-I',repo/'ref/NativeMetal-z6/objc/NativeAdrenoMetalV2','-I','abi','-I','mesa/include']
    sp.run(flags+['-fobjc-arc','-DMANET_Z9A','-DMANET_Z10','-DMANET_Z11','-DMANET_Z12','-DMANET_Z15',
                  '-DMANET_Z16','probe.m','-o','z17-probe.o'],check=True)
    sp.run(flags+['-Wall','-Wextra','-Werror',tools/'manet-z17-smoke.c','-o','z17-smoke.o'],check=True)
    sp.run([ld,'-arch','arm64e','-platform_version','ios','27.2','27.2','-syslibroot',sdk,'-dylib',
            '-install_name','/hakios/lib/libhakios26.dylib','-fixup_chains','-adhoc_codesign','-x',
            '-undefined','error','-F'+str(sdk/'System/Library/PrivateFrameworks'),'-o',lib,
            old/'display.o',old/'pixels.o','z17-probe.o','z17-smoke.o','-lSystem','-lobjc',
            '-framework','Foundation','-framework','CoreFoundation','-framework','IOMobileFramebuffer',
            '-framework','IOSurface','-framework','IOKit','-framework','Accelerate'],check=True)
    report(here/lib)

if __name__=='__main__':
    if '--client' not in sys.argv:
        driver()
    if '--driver' not in sys.argv:
        client()
