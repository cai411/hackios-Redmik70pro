"""Exercise the plugin's real FFI/registry and a test-only transport."""
from pathlib import Path
import os,runpy,subprocess
t=Path(__file__).resolve().parent
z=runpy.run_path(str(t/'manet-z70-source.py'))
work=t.parent/'out/z70-ffi-test/src'
z['stage_rust'](work)
cfg=z['previous']['parent']
p=work/'rust/backend-xnu-adreno/src/transport.rs'
s=p.read_text(encoding='utf8')
for a,b in [('next_queue: 1,','next_queue: 3,'),('next_fence: 1,','next_fence: 0x5301,'),
            ('chip_id: ADRENO740_CHIP_ID,','chip_id: 0x43051401,'),
            ('max_bo_bytes: 512 * 1024 * 1024,','max_bo_bytes: 8<<20,'),
            ('params_flags: params_flags::HOST_IMPORT | params_flags::OWNED_COHERENT,','params_flags: 0x40000049,'),
            ('va_size_override: None,','va_size_override: Some(32<<20),')]:
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,b)
p.write_text(s,encoding='utf8')
with (work/z['previous']['ffi']).open('ab') as f:f.write((t/'manet-z70-ffi-test.rs').read_bytes())
rustbin=cfg['cfg']['RUST']/'bin'
env=dict(os.environ,CARGO_HOME=str(cfg['old']/'cargo-home'),RUSTC=str(rustbin/'rustc.exe'),
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld')
env['PATH']=str(rustbin)+os.pathsep+env['PATH']
subprocess.run([rustbin/'cargo.exe','test','--offline','--locked','-p','native-metal-v2-ffi',
                '--lib','manet70_pair_registry','--','--nocapture'],cwd=work,env=env,check=True)
