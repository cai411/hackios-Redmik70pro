"""Check the exact staged z22d client against z22's kernel command builder."""
import tempfile,subprocess,runpy
from pathlib import Path
tools=Path(__file__).resolve().parent
stage=tools.parent/'out/z22d-parts'
suite=runpy.run_path(str(tools/'manet-z22d-test.py'))
for name,blob in suite['parts'].items():
    assert (stage/name).read_bytes()==blob,name
legacy=tools/'manet-z22a-integration.py'
env=dict(__file__=str(legacy))
exec(legacy.read_text().split('with tempfile.TemporaryDirectory() as folder:')[0],env)
kernel=env['kernel']
client=suite['client']
a=client.index('static int fake_ioctl(int fd,unsigned long cmd,struct ca22_req *r){')
b=client.index('static int run(',a)
io=env['client']
io=io[io.index('extern int request('):io.index('void drive(void)')]
client=client[:a]+io+client[b:client.index('    /* No interleaving')]+r"""
    assert(za_ok==25 && !za_failed && !za_groups[1].bad && first>=10000);
    free(za_src);
}
"""
client=client.replace('int main(void){','void drive(void){').replace(
    'for(unsigned a=0;a<5;a++){','for(unsigned cycle=0;cycle<5;cycle++)for(unsigned a=0;a<5;a++){').replace(
    'za_sent==a+1 && za_ok==a+1','za_sent==cycle*5+a+1 && za_ok==za_sent')
with tempfile.TemporaryDirectory() as folder:
    base=Path(folder)
    (base/'client.c').write_text(client)
    (base/'kernel.c').write_text(kernel)
    subprocess.run(['gcc','-std=c11','-I',stage,'-D_XOPEN_SOURCE=700','-pthread','-O2','-ffp-contract=off','-no-pie',
      '-fsanitize=address,undefined','-fno-sanitize-recover=all','client.c','kernel.c','-o','integration'],cwd=base,check=True)
    subprocess.run([base/'integration'],check=True)
