"""Render two post-filter layers over one output through the CA23 mock driver."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-integration.py')
src=path.read_text().replace('z85-final-parts','z88-final-parts').replace('manet-z85-user.py','manet-z88-user.py')
def edit(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
edit('ca23_done==20','ca23_done==22')
edit('c23_sent==20','c23_sent==22')
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r'''
    assert(!c41_consume(bottom,bottom,top,828));
    struct c50_tag old87=c50_current;
    struct c50_tag tag={.desktop=31,.polygon=73,.task=44,.base=(uintptr_t)bottom,.sid=9,.serial=7};
    c76_held=4;
    assert(!c87_open(&tag,quad,3));
    tag.serial=8;assert(!c87_open(&tag,quad,4) && !c23_gate);tag.serial=7;
    assert(c87_open(&tag,quad,4));
    c50_current=tag;
    for(unsigned y=0;y<1792;y++)c88_copy(bottom+832*y,828,1);
    c87_finish(tag);
    assert(c88_stat[4].copy_full==1 && !c87_submits && !c23_gate);
    tag.polygon++;c50_current=tag;
    assert(c87_open(&tag,quad,4));
    bottom[8*832+51]^=1;
    c87_finish(tag);
    assert(c88_stat[4].bypass==1 && c88_stat[4].changed==1);
    tag.polygon++;c50_current=tag;
    assert(c87_open(&tag,quad,4));
    c50_current.polygon++;
    assert(!c87_span(bottom,bottom,top,32));c50_current=tag;
    assert(!c87_span(bottom+826,bottom+826,top,3));
    assert(!c87_span(bottom,bottom,bottom+123,32));
    for(unsigned j=0;j<64;j++)fast[j]=oracle(top[j],bottom[j]);
    assert(c87_span(bottom,bottom,top,32));
    assert(!c87_span(bottom,bottom,top,32));
    uint32_t bg88[32];
    memcpy(bg88,bottom+32,128);
    assert(c87_span(bottom+32,bg88,top+32,32));
    memset(bg88,0,128);
    c87_finish(tag);
    assert(!memcmp(bottom,fast,256) && !c87_submits && c87_cpu==64 && !c23_gate);
    tag.polygon++;c50_current=tag;
    assert(c87_open(&tag,quad,4));
    for(unsigned j=0;j<64;j++)fast[j]=oracle(top[j],bottom[j]);
    assert(c87_span(bottom,bottom,top,64));
    memset(bottom+16,0x55,128);memset(fast+16,0x55,128);
    c88_copy(bottom+16,32,1);
    c87_finish(tag);
    assert(!memcmp(bottom,fast,256) && !c87_submits && c87_cpu==96 && !c87_invalid);
    for(unsigned layer=0;layer<2;layer++){
        tag.polygon++;c50_current=tag;
        assert(c87_open(&tag,quad,4));
        for(unsigned j=0;j<1792;j++){
            unsigned y=1791-j;uint32_t *dst=bottom+832*y;
            for(unsigned x=0;x<828;x++){
                fast[x]=0x80141234u+(x%16)+(layer<<12);
                expect[840*y+x]=oracle(fast[x],dst[x]);
            }
            uint32_t scratch88[828];
            if(layer)memcpy(scratch88,dst,3312);
            for(unsigned x=0;x<828;x+=207){
                if(layer && !x){
                    memcpy(dst,expect+840*y,207*4);
                    c88_copy(dst,207,2);
                }else c58_over(dst+x,layer?scratch88+x:dst+x,fast+x,207);
                if(layer)memset(scratch88+x,0,207*4);
                memset(fast+x,0,4*207);
            }
        }
        c87_finish(tag);
        assert(!c23_gate && !c87_owner && c87_whole==layer+1 && c70_done==layer+2);
        for(unsigned y=0;y<1792;y++)assert(!memcmp(bottom+y*832,expect+y*840,3312));
    }
    assert(c88_stat[4].forwarded==207*1792 && c88_stat[4].external==621*1792+32);
    assert(c88_stat[4].committed==(828+621)*1792);
    assert(c87_mixed && c87_peak==828*1792 && c87_complete_rows==1792 && !c87_invalid);
    assert(!c87_open(&tag,quad,4));
    c50_current=old87;c76_held=0;mapped=0;
    puts("PASS two ordered full layers with separate output and direct copies, changed serial, wrong task, overlap, missing row and scratch expiry");
''')
edit('c41_equal==2 && c52_complete==2 && c41_whole==1 && c52_area==828*1792+807*53',
     'c41_equal==4 && c52_complete==4 && c41_whole==3 && c52_area==3*828*1792+807*53')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
