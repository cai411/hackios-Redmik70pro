"""Replay two colliding rows against the exact staged down-gesture cache."""
from pathlib import Path
import os,subprocess,tempfile

root=Path(__file__).resolve().parents[1]
def run(stage):
    part=root/'out'/f'{stage}-final-parts'
    io=(part/'manet-z16f1-client.inc').read_text()
    cache=(part/'manet-z59-cache.inc').read_text()
    src='\n'.join([
        '#include <stdio.h>\n#include <string.h>\n#include <stdbool.h>\n#include <assert.h>\n#include <stdint.h>',
        io[io.index('#define ZB_GET('):io.index('static unsigned zb_active')],
        io[io.index('static bool zb_lock('):io.index('static bool zd_change(')],
        cache[:cache.index('static _Thread_local')],
        r'''
static unsigned count;
static void ref(uint32_t *d,const uint32_t *s,unsigned long n,const float *m){
    count++;
    for(unsigned i=0;i<n;i++)d[i]=s[i]+(unsigned)m[19];
}
int main(void){
    uint32_t s[256]={0},d[256]={0};
    float m[20]={0};m[19]=3;
    for(unsigned j=0;j<64;j++)c59_matrix(d,s,256,m,ref);
    count=0;
    unsigned base=c59_hits;
    for(unsigned j=0;j<1024;j++){
        s[64]=j%2;s[192]=3*(j%2);
        c59_matrix(d,s,256,m,ref);
        for(unsigned i=0;i<256;i++)assert(d[i]==s[i]+3);
    }
    assert(!c59_bad && c59_hits-base+count==1024);
    printf("%u %u\n",c59_hits-base,count);
    /* Mutate a byte away from the hash taps, then only a coefficient. */
    s[91]++;c59_matrix(d,s,256,m,ref);assert(d[91]==4);
    m[19]=4;c59_matrix(d,s,256,m,ref);assert(d[91]==5 && !c59_bad);
}'''])
    with tempfile.TemporaryDirectory(prefix='matrix109-',dir=root) as tmp:
        env=dict(os.environ,TMP=tmp,TEMP=tmp,TMPDIR=tmp)
        exe=Path(tmp)/'matrix.exe'
        obj=exe.with_suffix('.o')
        subprocess.run(['clang','-std=c11','-O2','-x','c','-','-c','-o',str(obj)],
                       input=src,text=True,cwd=tmp,env=env,check=True)
        subprocess.run(['clang',str(obj),'-o',str(exe)],cwd=tmp,env=env,check=True)
        return tuple(map(int,subprocess.check_output([str(exe)],text=True,timeout=8).split()))


if __name__=='__main__':
    a,b=run('z107'),run('z109')
    print('synthetic 1024 alternating rows (hits, CPU references) z107',a,'z109',b)
    assert a[0]==0 and b[0]>=1000
    print('PASS all output pixels, hidden interior mutation and coefficient change')
