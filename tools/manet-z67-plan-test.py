"""Host-only NativeMetal test. Synthetic GPU addresses never reach the driver."""
from pathlib import Path
import os
import runpy
import shutil
import subprocess as sp

tools=Path(__file__).resolve().parent
cfg=runpy.run_path(str(tools/'manet-z67-native.py'))
work=cfg['stage']/'plan-test'
src=cfg['src']
work.mkdir(exist_ok=True)
for rel in ['rust/metal-plan','schema/rust']:
    shutil.copytree(src/rel,work/rel,dirs_exist_ok=True)
manifest=(src/'Cargo.toml').read_text().split('[workspace.package]')[1].split('[profile.release]')[0]
(work/'Cargo.toml').write_text('[workspace]\nresolver="2"\nmembers=["schema/rust","rust/metal-plan"]\n'
                               '[workspace.package]\n'+manifest)
path=work/'rust/metal-plan/src/batch_builder.rs'
s=path.read_text(encoding='utf8')
assert s.count('mod plan_arena_tests {')==1
start=s.index('mod plan_arena_tests {')
end=s.index('    fn setup()',start)
# Only the test fixture changes. Use 8 MiB spacing so the three 5.69 MiB
# textures have disjoint virtual ranges. All shader and buffer tokens remain live.
fixture=s[start:end].replace('id * 0x10_0000','id * 0x80_0000').replace('if tex { w * 4 }','if tex && w==828 { 3328 } else if tex { w * 4 }')
assert 'id * 0x80_0000' in fixture and 'w==828' in fixture
test=(tools/'manet-z67-plan-test.rs').read_text()
path.write_text(s[:start]+fixture+test+'\n'+s[end:],encoding='utf8')
rustbin=cfg['cfg']['RUST']/'bin'
env=dict(os.environ,CARGO_HOME=str(cfg['old']/'cargo-home'),RUSTC=str(rustbin/'rustc.exe'),
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld')
env['PATH']=str(rustbin)+os.pathsep+env['PATH']
sp.run([rustbin/'cargo.exe','test','--offline','-p','metal-plan','--lib','--',
        '--nocapture'],cwd=work,env=env,check=True)
