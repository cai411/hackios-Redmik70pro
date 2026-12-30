from pathlib import Path
import subprocess,tempfile

t=Path(__file__).parent
cc=(t/'manet-z85-cc.inc').read_text()
assert cc==(t.parent/'out/z85-final-parts/manet-z85-cc.inc').read_text()
raw=cc[cc.index('struct c85_bucket'):cc.index('static void (*c84_op22_orig')]
src=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef unsigned id,SEL,Class,BOOL;
static uint64_t stamp;
static unsigned started,ended,c84_root;
static uint64_t z23_now(void){return stamp;}
#define object_getClass(o) (o)
'''+raw+r'''
static void begin(id obj,SEL cmd,BOOL appearing,BOOL animated){
    assert(cmd==11 && appearing==1 && animated==0);
    started++;stamp+=30;
    if(obj==1){
        c85_appear(2,cmd,appearing,animated);
        stamp+=5;
    }
}
static void finish(id obj,SEL cmd){
    assert(cmd==12);ended++;stamp+=7;
}
int main(void){
    for(unsigned bits=0;bits<32;bits++)
        assert(c85_should_wrap(bits&1,bits&2,bits&4,bits&8,bits&16)==(bits==15));
    c85_appear_orig=begin;c85_finish_orig=finish;
    c85_appear(1,11,1,0);c85_finish(1,12);
    assert(!c85_size && started==2 && ended==1);
    c84_root=1;c85_phase=1;
    c85_appear(1,11,1,0);c85_finish(1,12);
    assert(!c85_drop && !c85_depth && started==4 && ended==2);
    assert(c85_size==3 && c85_bins[0].self==35 && c85_bins[0].peak==65);
    assert(c85_bins[1].self==30 && c85_bins[2].self==7);
    for(unsigned j=0;j<2;j++){
        unsigned m=c85_begin(4,3,99);stamp+=3;c85_end(m);
    }
    assert(c85_bins[3].count==2 && c85_bins[3].repeat==1 && c85_bins[3].self==6);
    for(unsigned j=0;j<64;j++)assert(c85_begin(1,1,0));
    assert(!c85_begin(1,1,0) && c85_drop==1);
    while(c85_depth)c85_end(c85_depth);
    puts("PASS 32 first-presentation conditions, unchanged lifecycle arguments, nested child timing, repeated layouts and depth guard");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'children.c'
    f.write_text(src)
    exe=f.with_suffix('.exe')
    subprocess.run(['clang','-std=c11',f,'-o',exe],check=True)
    subprocess.run([exe],check=True)
