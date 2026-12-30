from pathlib import Path
import runpy,subprocess
t=Path(__file__).resolve().parent
g=runpy.run_path(str(t/'manet-z67b-native.py'))
work=g['stage']
for rel,blob in g['inputs']().items():
    assert (work/'src'/rel).read_bytes()==blob
pair=(t/'manet-z67b-pair.rs').read_text().replace('#[cfg(target_os = "ios")]','')
host=work/'pair_test.rs'
host.write_text((t/'manet-z67b-pair-test.rs').read_text()+pair)
exe=host.with_suffix('.exe')
rust=g['parent']['cfg']['RUST']/'bin/rustc.exe'
subprocess.run([rust,'--edition=2024','--test',host,'-o',exe,'-Clinker=clang.exe',
                '-Clink-arg=-fuse-ld=lld'],check=True)
subprocess.run([exe],check=True)
