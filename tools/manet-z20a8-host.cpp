#include <cassert>
#include <cstring>
#include <cstdio>
#include "manet-z20a4-solid.h"
struct b5f_state {unsigned pos=382,frames=0,wraps=0,last=0,fail=0;};
static z20_scene z20_scene_active={3,{{0,0,828,1792,0xff0000ff},{0,0,414,1792,0xffff0000},{0,448,828,1344,0x80008000}}};
static uint64_t c22_now(){static uint64_t n;return n+=4000000;}
static uint32_t c53_pkt(unsigned op,unsigned len){assert(op==16 && len>0 && len<8192);return len;}
static unsigned z20_emit(uint32_t *p,unsigned n,const z20_scene *s){
    assert(n==177 && z20_valid(s));p[0]=s->layers[1].x1;p[176]=1;return n;
}
static bool c33_kick(b5f_state *a,uint32_t *ring,unsigned from,unsigned end,unsigned seq){
    assert(a->pos==from && end<=8187);
    if(end==377){
        assert(ring[from]==8191-from && ring[0]==376);
        a->wraps++;
    }else{
        assert(end==from+177 && seq==0x6800+a->frames);
        a->last=ring[from];a->frames++;
    }
    a->pos=end+5;
    return true;
}
static bool c33_wait(b5f_state *a,unsigned pos,unsigned seq){return a->pos==pos && seq!=a->fail;}
#define hakios_say std::printf
#include "manet-z20a8-stream.inc"
int main(){
    uint32_t ring[8192]={};
    b5f_state a;
    assert(stream28(&a,ring) && a.pos==382 && a.frames==120 && a.last==414 && a.wraps==3);
    for(unsigned i=0;i<120;i++){
        b5f_state b;b.fail=0x6800+i;
        assert(!stream28(&b,ring) && b.frames==i+1);
    }
}
