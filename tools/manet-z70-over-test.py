"""Compile the actual XNU backend with a host-only Adreno 750 mock."""
from pathlib import Path
import os,runpy,subprocess,shutil,tempfile
tools=Path(__file__).resolve().parent
cfg=runpy.run_path(str(tools/'manet-z67-native.py'))
work=tools.parent/'out/z70-over-test'
src=tools.parent/'out/z67b-native/src'
members=['schema/rust','rust/metal-plan','rust/backend-xnu-adreno']
work.mkdir(exist_ok=True)
for rel in members:
    shutil.copytree(src/rel,work/rel,dirs_exist_ok=True)
package=(src/'Cargo.toml').read_text().split('[workspace.package]')[1].split('[profile.release]')[0]
(work/'Cargo.toml').write_text('[workspace]\nresolver="2"\nmembers='+str(members)+'\n[workspace.package]\n'+package)
backend=work/members[-1]/'src'
path=backend/'lib.rs'
with path.open('a',encoding='utf8') as f:
    for file in ('manet-z70-over.rs','manet-z70-over-test.rs'):
        f.write('\n'+(tools/file).read_text(encoding='utf8'))
with (backend/'transport.rs').open('a',encoding='utf8') as f:
    f.write("""
#[cfg(test)]
impl MockXnuTransport {
    pub fn start_manet_fixture(&mut self){
        self.next_queue=3;
        self.next_fence=0x5301;
        // Separate backing handles from registry token IDs in this fixture.
        self.next_handle=73;
    }
}
""")
rustbin=cfg['cfg']['RUST']/'bin'
env=dict(os.environ,CARGO_HOME=str(cfg['old']/'cargo-home'),RUSTC=str(rustbin/'rustc.exe'),
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld')
env['PATH']=str(rustbin)+os.pathsep+env['PATH']

# Reuse the real z69 IOKit handlers, replacing only the OS object wrappers and
# final synchronous A2D worker with the original z69 host fixture. Rust sends
# each method through the NativeMetal backend and records the exact input.
base=(tools/'manet-z69-texture-test.cpp').read_text(encoding='utf8')
if base.count('int main(){')!=1:raise ValueError('z69 fixture changed')
code=base.split('int main(){')[0].replace('#include "manet-z20a6-submit.h"','')+r"""
int main(int argc,char **argv) {
    using namespace manet69;
    assert(argc==3);
    const bool imported=!strcmp(argv[1],"imports");
    FILE *file=fopen(argv[2],"rb");
    assert(file);
    auto read=[&](void *out,size_t n){assert(fread(out,1,n,file)==n);};
    Test t{};
    alignas(16) uint8_t desc[16384]={};
    Mem mem[4]={{desc,sizeof(desc)}};
    Surface surfaces[3];
    for(unsigned i=0;i<4;i++){
        uint64_t input[5]={},va=0;
        read(input,sizeof(input));
        assert(input[0]==0x000000034e544e4cULL && input[1]==73+i);
        bool direct=imported && i>0;
        if(direct){
            auto &s=surfaces[i-1];
            mem[i]={images[i-1],sizeof(images[i-1])};
            s.memory=&mem[i];s.kbase=mem[i].p;s.kpixels=s.kbase+16384;
            t.imports20[i]=&s;
        } else if(i)mem[i]={images[i-1]+16384,Bytes};
        auto &b=t.buffers[i];
        b={&mem[i],input[1],0,i?Bytes:16384u,direct?0u:100u+i,direct?0u:1u};
        assert(t.stage18(b,input+1,&va)==0 && va==input[2]);
        assert(t.access69[i]==(direct && i!=3?Read:ReadWrite));
    }
    for(unsigned frame=1;frame<=2;frame++){
        uint64_t manifest[22]={},wait[3]={},result=0;
        read(manifest,sizeof(manifest));read(wait,sizeof(wait));read(desc,sizeof(Over));
        assert(manifest[0]==0x000000154e544e4cULL && wait[0]==0x000000064e544e4cULL);
        reply=0x5300u+frame;
        IOExternalMethodArguments args{sizeof(manifest),8,manifest,&result},w{24,0,wait,nullptr};
        assert(t.texture69(&args)==0 && calls==frame && result==reply);
        assert(wait[1]==reply && wait[2]==40000000 && t.wait69(&w)==0);
        assert(t.sequence69==frame && t.fence69==reply);
        assert(t.texture69(&args)!=0 && calls==frame);
    }
    assert(fgetc(file)==EOF && !ferror(file));
    fclose(file);
    printf("PASS %s: Rust BO_MAP and 2x Method 21/6 accepted by z69 C++ handlers (mock A2D)\n",argv[1]);
}
"""
with tempfile.TemporaryDirectory(dir=work) as tmp:
    env.update(MANET_TRACE_DIR=tmp,TEMP=tmp,TMP=tmp)
    subprocess.run([rustbin/'cargo.exe','test','--offline','-p','backend-xnu-adreno','--lib',
        'manet_over_test::','--','--nocapture'],cwd=work,env=env,check=True)
    exe=work/'wire-test.exe'
    subprocess.run(['clang++.exe','-std=c++17','-Wall','-Wextra','-Werror','-O2',
                    '-I',tools,'-x','c++','-','-o',exe],input=code,text=True,env=env,cwd=work,check=True)
    for label in ['owned','imports']:
        subprocess.run([exe,label,Path(tmp)/(label+'.bin')],cwd=work,env=env,check=True)
