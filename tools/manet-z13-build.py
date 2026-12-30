"""Build a private NativeMetal diagnostic bundle from the pinned local checkout."""
from pathlib import Path
import os,runpy,subprocess as sp,tarfile,sys
tools=Path(__file__).resolve().parent
root=tools.parent
base=runpy.run_path(str(tools/'manet-var53c37z9-link.py'))
work=root/'out/z13-parts'
nm=work/'src'
parts=base['PARTS']
def rust():
    work.mkdir(exist_ok=True)
    if not nm.exists():
        assert sp.check_output(['git','-C',base['NM'],'rev-parse','HEAD'],text=True).strip()=='13fdbead63070f54d7f0a95dfbbac80874fc1c81'
        if sp.check_output(['git','-C',base['NM'],'status','--porcelain']):
            raise ValueError('NativeMetal checkout changed')
        with sp.Popen(['git','-C',base['NM'],'archive','HEAD'],stdout=sp.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout,mode='r|') as archive:
                archive.extractall(nm,filter='data')
            assert proc.wait()==0
    for name in ['metal-plan/src/batch_builder.rs','backend-xnu-adreno/src/lib.rs','native-metal-v2-ffi/src/lib.rs']:
        rel='rust/'+name
        s=(base['NM']/rel).read_text(encoding='utf8')
        if name.startswith('metal-plan'):
            s+="""
impl CommandPlan {
    pub fn manet_blit(&self) -> Option<(NmResourceToken,NmResourceToken)> {
        match self.ops.as_slice() {
            [PlannedOp::BlitCopyBuffer {src,src_offset:16384,dst,dst_offset:16384,size_bytes:98304}] => Some((*src,*dst)),
            _ => None,
        }
    }
}
"""
        elif name.startswith('backend'):
            s+='\n'+(tools/'manet-z13-backend.rs').read_text(encoding='utf8')
        else:
            start=s.index('        // Phase 1 (locked):',s.index('fn batch_commit_impl('))
            end=s.index('\n}\n',start)+3
            s=s[:start]+(tools/'manet-z13-commit.rs').read_text(encoding='utf8')+'\n'+s[end:]
        (nm/rel).write_text(s,encoding='utf8',newline='\n')
    cfg=base['cfg']
    rustbin=cfg['RUST']/'bin'
    env=dict(os.environ,RUSTC_BOOTSTRAP='1',CARGO_HOME=str(parts/'cargo-home'),RUSTC=str(rustbin/'rustc.exe'),
        CARGO_TARGET_DIR=str(work/'target'),SDKROOT=base['SDK'],IPHONEOS_DEPLOYMENT_TARGET='27.2',
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld',
        CARGO_PROFILE_RELEASE_PANIC='abort',CARGO_PROFILE_RELEASE_OPT_LEVEL='z')
    env['PATH']=str(rustbin)+os.pathsep+env['PATH']
    sp.run([rustbin/'cargo.exe','rustc','--offline','-Zbuild-std=std,panic_abort','--release','--locked',
        '--target',cfg['IOS'],'-p','native-metal-v2-ffi','--lib','--crate-type','staticlib','--',
        '--emit=llvm-bc','-C','lto=fat','-C','embed-bitcode=yes'],cwd=nm,env=env,check=True)
    release=work/'target'/cfg['IOS']/'release'
    lib=(release/'libnative_metal_v2_ffi.a').read_bytes()
    [bc]=[a.with_name(a.stem[3:]+'.bc') for a in release.rglob('libnative_metal_v2_ffi-*.a') if a.read_bytes()==lib]
    base['run'](parts/'pac-full.exe',bc,work/'native.pac.bc')
    base['run']('clang','-target','arm64e-apple-ios27.2','-isysroot',base['SDK'],'-Oz','-c',work/'native.pac.bc','-o',work/'native.pac.o')

def link():
    run = base['run']
    SDK = base['SDK']
    NM = nm
    (work/'z9.exports').write_text('\n'.join(base['EXPORTS']+['_manet_z13_receipt'])+'\n',encoding='ascii')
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
''','z13',work.relative_to(root).as_posix()]
    run(*link)

if __name__=='__main__':
    if (work/'NativeAdrenoMetal-slim').exists():raise FileExistsError(work)
    if 'link' not in sys.argv:rust()
    if 'rust' not in sys.argv:link()
