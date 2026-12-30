from pathlib import Path
import runpy,subprocess,tempfile
tools=Path(__file__).resolve().parent
m=runpy.run_path(str(tools/'manet-z70-gesture.py'))
code=m['generate']()
compiled=m['root']/'dist/xnu27-var53c37z70/goodix.c'
if compiled.exists() and compiled.read_bytes()!=code:raise ValueError('different kernel source')
def extract(b):
    s=b.decode('utf8')
    a=s.index('                    x37=',s.index('if(step37==0){'))
    c=s.index('                    if(!seq37)y37=',a)
    return 'if(!step37){'+s[a:s.index('                    if(!seq37)printf',a)]+'}else{'+s[c:s.index('                    hakios_touch_post(HAKIOS_TOUCH_MOVE',c)]+'}'
source='''
#include <assert.h>
#include <stdio.h>
struct point{unsigned x,y;};
static struct point at(int old,unsigned seq37,unsigned step37){
    unsigned x37=0,y37=0,ms=0;
    unsigned target=step37;
    for(step37=0;step37<=target;step37++){
        if(old){OLD}else{NEW}
    }
    return (struct point){x37,y37};
}
int main(void){
    for(unsigned g=0;g<4;g++)for(unsigned i=0;i<=24;i++){
        struct point p=at(0,g,i);
        assert(p.x<65536 && p.y<65536);
        if(g<3){struct point q=at(1,g,i);assert(p.x==q.x && p.y==q.y);}
        else assert(p.x==57671 && p.y==300+i*2200);
    }
    puts("PASS first 3 swipes unchanged, fourth top right (57671,300) -> (57671,53100), 24 moves");
}
'''.replace('OLD',extract(m['prior'].read_bytes())).replace('NEW',extract(code))
with tempfile.TemporaryDirectory(dir=m['root']/'out') as d:
    exe=Path(d)/'gesture.exe'
    subprocess.run(['clang.exe','-x','c','-std=c11','-Wall','-Werror','-','-o',exe],input=source,text=True,check=True)
    subprocess.run([exe],check=True)
