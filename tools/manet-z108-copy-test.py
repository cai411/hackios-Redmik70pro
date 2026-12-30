"""Exercise the direct copy path offline with actual z105 descriptor and atomic helpers."""
from pathlib import Path
import os
import runpy
import subprocess
import tempfile


def source():
    tools=Path(__file__).resolve().parent
    parts=runpy.run_path(str(tools/'manet-z108-user.py'))['inputs']()
    def section(file,start,stop):
        text=parts['manet-z'+file].decode()
        i=text.index(start)
        return text[i:text.index(stop,i)]
    renderer=parts['manet-z16e-render.inc']
    assert renderer.index(b'if(group==2 && c106_copy(')<renderer.index(b' && c78_sample(')
    return '\n'.join([
        PRELUDE,
        section('16f1-client.inc','#define ZB_GET(','static unsigned zb_active'),
        section('22-geometry.h','struct z22_key {','static float z22_float('),
        section('22-geometry.h','static const uint8_t *z22_ptr(','static int z22_q('),
        '#define z22_view_row(a,b,c) 0',
        section('82-sample.inc','static int c78_view(','static void c78_mask_snapshot('),
        section('16e-render.inc','typedef void (*zd_sampler_fn)','static void zd_fallback('),
        section('16e-render.inc','struct __attribute__((aligned(64))) c106_copy_stat','static void zc_dump('),
        section('16e-render.inc','static int c106_copy(','static void zd_sample('),
        'static void report(void){',
        section('16e-render.inc','    say("manet-z106c:','    unsigned rows=0,misses=0;'),
        '}',
        TEST,
    ])


PRELUDE=r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#define say printf
static unsigned c76_held=4,c41_on,c78_fault,zc_reject[6],opened=1;
static int c23_window(void){return opened;}
'''


TEST=r'''
enum { WIDTH=623, HEIGHT=8, STRIDE=WIDTH*4+3 };
static uint8_t desc[128],info[64],image[HEIGHT*STRIDE];
static uint32_t pixels[258];
static unsigned refcalls,fault;
static void word(uint8_t *p,unsigned v){memcpy(p,&v,4);}
static void position(unsigned x,unsigned y){
    word(desc+52,x*65536+32768);
    word(desc+60,y*65536+32768);
}
static void setup(void){
    uint8_t *p=image;
    uint64_t stride=STRIDE;
    memcpy(info,&p,8);memcpy(info+16,&stride,8);
    word(info+24,WIDTH);word(info+28,HEIGHT);
    word(info+32,(WIDTH<<16)-1);word(info+36,(HEIGHT<<16)-1);
    p=info;memcpy(desc,&p,8);
    word(desc+56,65536);
    position(255,3);
}
static void reference(const uint8_t *sd,unsigned n,uint32_t *dst,unsigned flags){
    assert(n==256 && sd==desc && flags==0x80808080u);
    unsigned left=z22_word(desc+52)>>16,y=z22_word(desc+60)>>16;
    for(unsigned i=0;i<n;i++)memcpy(dst+i,image+y*STRIDE+(left+i)*4,4);
    if(fault)dst[61]^=1;
    refcalls++;
}
static int row(unsigned k){return c106_copy(k,reference,desc,256,pixels+1,0x80808080u);}
static void check(unsigned k){
    struct c106_copy_stat *s=&c106_copy_stats[k-1];
    unsigned calls=refcalls;
    for(unsigned t=0;t<257;t++){
        unsigned x=k==1?255:WIDTH-256, y=k==1?3:HEIGHT-1;
        position(x,y);
        memset(pixels,0xcc,sizeof(pixels));
        image[y*STRIDE+4*x+(17*t)%1024]^=(uint8_t)(t+5);
        assert(row(k));
        assert(!memcmp(pixels+1,image+y*STRIDE+4*x,1024));
        assert(pixels[0]==0xcccccccc && pixels[257]==0xcccccccc);
        assert(s->checks==(t<32?t+1:t==256?33:32));
        assert(s->ticket==s->checks+s->copied && refcalls-calls==s->checks);
    }
    assert(s->copied==224 && !c106_copy_bad);
}
int main(void){
    for(unsigned i=0;i<sizeof(image);i++)image[i]=(uint8_t)(i*11+i/251);
    setup();
    assert(!row(0) && !row(3) && !row(4));
    assert(!c106_copy(1,reference,desc,255,pixels,0));
    assert(!c106_copy(1,reference,desc,257,pixels,0));
    assert(!c106_copy(3,reference,desc,256,pixels,1));
    assert(!c106_copy(1,reference,NULL,256,pixels,0));
    assert(!c106_copy(1,reference,desc,256,NULL,0));
    assert(!c106_copy(1,reference,desc,256,(uint32_t *)(void *)(image+12),0));
    assert(!c106_copy(2,reference,desc,256,(uint32_t *)(uintptr_t)(UINTPTR_MAX-7),0));
    for(unsigned i=52;i<=60;i+=4){
        unsigned old=z22_word(desc+i);
        word(desc+i,old+1);assert(!row(1) && !row(2));
        word(desc+i,old-1);assert(!row(1) && !row(2));
        word(desc+i,old);
    }
    position(WIDTH-256,0);assert(!row(1));
    position(0,HEIGHT-1);assert(!row(1));
    position(WIDTH-255,0);assert(!row(1) && !row(2));
    position(0,HEIGHT);assert(!row(1) && !row(2));
    position(65535,0);assert(!row(1) && !row(2));
    position(0,65535);assert(!row(1) && !row(2));
    setup();word(info+24,WIDTH-1);assert(!row(1));
    setup();word(info+16,WIDTH*4-1);assert(!row(2));
    setup();uint8_t *bad=(uint8_t *)(uintptr_t)(UINTPTR_MAX-4);
    memcpy(info,&bad,8);assert(!row(1));
    setup();opened=0;assert(!row(1));opened=1;
    c76_held=3;assert(!row(1));c76_held=4;
    zc_reject[2]=1;assert(!row(2));zc_reject[2]=0;
    c41_on=1;assert(!row(1));c41_on=0;
    c78_fault=1;assert(!row(2));c78_fault=0;
    assert(!refcalls && !c106_copy_stats[0].ticket && !c106_copy_stats[1].ticket);
    check(1);check(2);report();
    position(255,3);
    for(unsigned i=257;i<512;i++)assert(row(1));
    fault=1;assert(row(1));
    assert(c106_copy_bad && zc_reject[1] && !row(1) && !row(2));
    assert(memcmp(pixels+1,image+3*STRIDE+4*255,1024));
    assert(c106_copy_stats[0].copied==479 && c106_copy_stats[0].checks==34);
    puts("PASS 256 centres, live odd pitch, edge and alias refusal, first 32 checks per kind, periodic fault shutdown");
}
'''


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='copy108-',dir=Path(__file__).resolve().parents[1]) as folder:
        env=dict(os.environ,TMP=folder,TEMP=folder,TMPDIR=folder)
        exe=Path(folder)/'copy-test.exe'
        obj=Path(folder)/'copy-test.o'
        subprocess.run(['clang','-std=c11','-O2','-Wall','-Werror','-c','-x','c','-','-o',str(obj)],
                       input=source(),text=True,check=True,env=env,cwd=folder)
        subprocess.run(['clang',str(obj),'-o',str(exe)],check=True,env=env,cwd=folder)
        results=subprocess.check_output([str(exe)],text=True,timeout=10).splitlines()
    if results[0]!='manet-z106c: copy1=224 copy2=224 checks=66 bad=0':
        raise RuntimeError(results)
    assert results[2]=='manet-z107c: flagged=514 checks=66 copied=448',results
    print('\n'.join(results))
