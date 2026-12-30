"""Render two post-filter layers over one output through the CA23 mock driver."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-integration.py')
src=path.read_text().replace('z85-final-parts','z108-final-parts').replace('manet-z85-user.py','manet-z108-user.py')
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
    {
        struct c50_tag writer={.polygon=70,.task=41,.image=(uintptr_t)top,
            .width=828,.height=1792,.pitch=3360,.phase76=4};
        unsigned y=0;
        while(y<128 && !c89_key(top+840*y,828))y++;
        assert(y<128);
        uint32_t *src=top+840*y;
        uint32_t *key=(uint32_t *)c89_key(src,828);
        assert(key && !c89_key(key,7) && !c89_key(key+1,828));
        c89_done(writer,1);
        unsigned oldsw=sw[16],oldop=state[0x138];
        sw[16]=1;state[0x138]=0;
        assert(c89_plain(tag,state) && c89_stats[4].prior_gpu==1);
        state[0x138]=1;assert(!c89_plain(tag,state));
        sw[16]=oldsw;state[0x138]=oldop;
        c50_current=tag;
        c89_save(&writer,src,828,C89_GPU);
        c89_read(writer.image,3360,src,bottom,828);
        assert(c89_stats[4].gpu==1 && c89_stats[4].matched==1);
        *key^=1;c89_read(writer.image,3360,src,bottom,828);*key^=1;
        assert(c89_stats[4].diff==1);
        c50_current.task=41;c89_read(writer.image,3360,src,bottom,828);
        c50_current=tag;
        c89_pages[c89_index((uintptr_t)key)].when-=100000;
        c89_read(writer.image,3360,src,bottom,828);
        assert(c89_stats[4].expired==2 && c89_stats[4].hit==1);
        c89_save(&writer,src,828,C89_CPU);
        c89_read(writer.image,3328,src,bottom,828);
        assert(c89_stats[4].cpu==1 && c89_stats[4].matched==1);
        c76_held=3;c89_read(writer.image,3360,src,bottom,828);
        assert(!c89_stats[3].hit);c76_held=4;
        unsigned g89=zc_group;
        for(unsigned p=2;p<=4;p++){
            struct c50_tag big=writer;big.pitch=3328;
            stamp+=50000;c56_base[p-1]=stamp-20000;
            c76_held=p;zc_group=p==4?2:1;
            assert(!c76_open(&big,quad,4,state) && !c23_gate);
            c77_ready[p]=8;
            assert(c76_open(&big,quad,4,state) && c89_stats[p].priority==1);
            assert(!c76_finish(big) && !c23_gate);
            struct c40_vertex tiny[4]={{.w=1},{.x=400,.w=1,.uv={1,0}},
              {.x=400,.y=47,.w=1,.uv={1,1}},{.y=47,.w=1,.uv={0,1}}};
            assert(!c76_open(&big,tiny,4,state) && !c23_gate && c89_stats[p].scaled_skip==1);
            c77_ready[p]=0;
        }
        zc_group=g89;
        puts("PASS large target priority after eight misses, both pans and pull-down");
        puts("PASS producer window, GPU, modified bytes, same task, expired, pitch mismatch and phase isolation");
    }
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
