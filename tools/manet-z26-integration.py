"""Exercise staged z26 against the z23 packet decoder under ASan/UBSan."""
from pathlib import Path
fixture=Path(__file__).with_name('manet-z23-integration.py')
src=fixture.read_text()
def edit(a,b):
    global src
    if src.count(a)!=1:raise ValueError(a)
    src=src.replace(a,b)
edit('out/z23-parts','out/z26-parts')
edit('manet-z23-user.py','manet-z26-user.py')
edit("old.index('static bool zb_partial(')","old.index('static bool zd_change(')")
edit('#include "manet-z23-client.inc"','#include "manet-z23-client.inc"\n#include "manet-z24-client.inc"')
edit('ca23_done==6','ca23_done==9')
edit('assert(c23_sent==6);','assert(c23_sent==9);')
edit('c23_dump();free(c23_src);free(c23_cache);','c23_dump();c24_dump();free(original);free(extra);free(c23_cache);')
edit('    c23_init();','    c23_init();uint32_t *original=c23_src,*extra=c24_work.f;')
edit('void drive(void){',r"""
static uint32_t overlay[840*2],composed[840*2];
static void sample(uint32_t *buf,unsigned x,unsigned y,unsigned n){
    struct { void *src;uint64_t unused,stride;uint32_t w,h,lx,ly; } info={
        buf,0,3360,257,2,(257u<<16)-1,(2u<<16)-1
    };
    uint8_t sd[68]={0};void *p=&info;
    memcpy(sd,&p,8);
    unsigned args[]={x*65536+32768,65536,y*65536+32768};
    memcpy(sd+52,args,sizeof(args));
    c24_note(2,sd,n,buf+840*y+x,c26_scope());
}
static void frames(void){
    fill(257,2);
    for(unsigned i=0;i<1680;i++)overlay[i]=0x7f112233;
    zc_group=3;c24_begin(1);assert(!c24_epoch);c24_end(1);zc_group=2;
    c24_touch_until=stamp+16667;c24_begin(1);assert(!c24_epoch);c24_end(1);
    stamp+=20000;
    for(unsigned frame=0;frame<3;frame++){
        c24_begin(1);assert(c24_epoch);
        for(int y=1;y>=0;y--)for(unsigned x=0;x<257;x+=191){
            unsigned n=x?66:191,i=y*840+x;
            sample(top,x,y,n);sample(bottom,x,y,n);
            int hit=c24_pair(top+i,bottom+i,out+i,n);
            assert(hit==(frame>0));
            if(!frame && y==1 && x){
                assert(c25_priority==c24_epoch && c25_priority);
                unsigned before=c25_deferred;
                assert(!c23_span(top,bottom,out,123,4));
                assert(c25_deferred==before+1);
            }
            if(hit){
                assert(!memcmp(out+i,expect+i,4*n));
                sample(overlay,x,y,n);
                int chain=c24_pair(overlay+i,out+i,composed+i,n);
                assert(chain==(frame==2));
                if(chain)for(unsigned j=i;j<i+n;j++)assert(composed[j]==oracle(overlay[j],expect[j]));
            }
        }
        c24_end(1);
        if(frame<2){
            assert(pending && !c23_collect());pending(NULL);pending=NULL;
            assert(c23_collect() && c24_audited==frame+1);
        }else assert(!pending);
        stamp+=20000;
    }
    assert(c24_sent==2 && c24_chains==1 && c24_chain_ok==1);
    assert(c24_first==1028 && c24_reuse==514 && c24_chain_first==514);
    c24_begin(1);sample(top,0,0,191);sample(bottom,0,0,191);
    top[33]^=1;assert(!c24_pair(top,bottom,out,191));top[33]^=1;
    c24_end(1);assert(!pending);
    stamp=16667*100;
    assert(!c24_epoch && (c26_scope()&C26_BUCKET));
    sample(top,0,0,257);sample(bottom,0,0,257);
    stamp+=16667;
    assert(!c24_pair(top,bottom,out,257) && c26_invalid==1);
    top[5]^=1;top[845]^=1;
    for(unsigned y=0;y<2;y++){
        sample(top,0,y,257);sample(bottom,0,y,257);
        assert(!c24_pair(top+840*y,bottom+840*y,out+840*y,257));
    }
    assert(pending && c26_scope_jobs==1);
    pending(NULL);pending=NULL;assert(c23_collect());
    stamp+=16667;
    sample(top,0,0,257);sample(bottom,0,0,257);
    assert(c24_pair(top,bottom,out,257) && c26_hits==1);
    for(unsigned j=0;j<257;j++)assert(out[j]==oracle(top[j],bottom[j]));
    sample(top,0,0,257);sample(bottom,0,0,257);bottom[1]^=1;
    assert(!c24_pair(top,bottom,out,257));bottom[1]^=1;
    top[5]^=1;top[845]^=1;
    puts("PASS independent bucket, expiry, audited replay, stale input");
    puts("PASS 257x2 split rows, odd pitch, first-touch defer, stale input and three-layer replay");
}
void drive(void){""")
edit('    fault=1;assert','    frames();\n    fault=1;assert')
exec(compile(src,str(fixture),'exec'),dict(__file__=str(fixture)))
