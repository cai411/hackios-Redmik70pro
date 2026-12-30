"""Render two post-filter layers over one output through the CA23 mock driver."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-integration.py')
src=path.read_text().replace('z85-final-parts','z87-final-parts').replace('manet-z85-user.py','manet-z87-user.py')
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
    c50_current=tag;c50_current.polygon++;
    assert(!c87_span(bottom,bottom,top,32));c50_current=tag;
    assert(!c87_span(bottom+826,bottom+826,top,3));
    assert(!c87_span(bottom,bottom,bottom+123,32));
    for(unsigned j=0;j<64;j++)fast[j]=oracle(top[j],bottom[j]);
    assert(c87_span(bottom,bottom,top,32));
    assert(!c87_span(bottom,bottom,top,32));
    assert(c87_span(bottom+32,bottom+32,top+32,32));
    c87_finish(tag);
    assert(!memcmp(bottom,fast,256) && !c87_submits && c87_cpu==64 && !c23_gate);
    for(unsigned layer=0;layer<2;layer++){
        tag.polygon++;c50_current=tag;
        assert(c87_open(&tag,quad,4));
        for(unsigned j=0;j<1792;j++){
            unsigned y=1791-j;uint32_t *dst=bottom+832*y;
            for(unsigned x=0;x<828;x++){
                fast[x]=0x80141234u+(x%16)+(layer<<12);
                expect[840*y+x]=oracle(fast[x],dst[x]);
            }
            for(unsigned x=0;x<828;x+=207){
                c58_over(dst+x,dst+x,fast+x,207);
                memset(fast+x,0,4*207);
            }
        }
        c87_finish(tag);
        assert(!c23_gate && !c87_owner && c87_whole==layer+1 && c70_done==layer+2);
        for(unsigned y=0;y<1792;y++)assert(!memcmp(bottom+y*832,expect+y*840,3312));
    }
    assert(c87_mixed && c87_peak==828*1792 && c87_complete_rows==1792 && !c87_invalid);
    assert(!c87_open(&tag,quad,4));
    c50_current=old87;c76_held=0;mapped=0;
    puts("PASS two ordered full post-filter layers, changed serial, wrong task, overlap, missing row and scratch expiry");
''')
edit('c41_equal==2 && c52_complete==2 && c41_whole==1 && c52_area==828*1792+807*53',
     'c41_equal==4 && c52_complete==4 && c41_whole==3 && c52_area==3*828*1792+807*53')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
