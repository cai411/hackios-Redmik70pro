"""Run the generated polling loop against transient and changing lists."""
import subprocess,tempfile
from pathlib import Path
s=Path('tmp/libsrc/inject26.var53c37f1-ready.c').read_text()
gate=s[s.index('static unsigned need37f'):s.index('static void *register37')]
poll=s[s.index('int services=-1;',s.index('static void *register37')):s.index('if(services<0)noReply37++')]
test=r"""
#include <stdbool.h>
#include <assert.h>
typedef int CFArrayRef;
static unsigned n,logs,t,mode;
#define mach_absolute_time() t
#define micros(x) (x)
#define usleep(x) (t+=(x))
#define CFRelease(x) ((void)0)
#define CFArrayGetCount(x) ((x)-1)
static int next(void){
    n++;
    switch(mode){
        case 0:return 0;
        case 1:return 1;
        case 2:return 2;
        case 3:return 3;
        case 4:return n==3?0:3;
        case 5:return n<8?2:3;
        case 6:return 3;
        default:return n%2?3:2;
    }
}
#define IOHIDEventSystemClientCopyServices(x) next()
static unsigned classify37f(int list,unsigned round,bool log){
    if(log)logs++;
    return mode==6 && n>2?10:1;
}
""" + gate + r"""
static void check(unsigned m,unsigned attempts,unsigned steps,unsigned ready,unsigned elapsed){
    mode=m;n=logs=0;t=elapsed;
    unsigned started=0,round=0;
""" + poll + r"""
    assert(n==steps && logs==(mode>=2?ready:0));
    assert((stable && stable>=need37f(services,attempts))==ready);
}
int main(void){
    check(0,0,10,1,0);check(1,0,8,1,0);check(0,1,20,1,0);
    check(2,0,8,1,0);check(2,1,16,1,0);check(3,0,3,1,0);
    check(4,0,6,1,0);check(5,0,10,1,0);check(6,1,5,1,0);
    check(7,0,32,0,0);check(3,0,2,0,154000000);
}
"""
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'poll'
    for cc in ('gcc','clang-21'):
        subprocess.run([cc,'-x','c','-','-o',exe],input=test,text=True,check=True)
        subprocess.run([exe],check=True)
        print(cc,'11 polling cases passed')
