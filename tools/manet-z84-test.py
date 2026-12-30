"""Exercise post-sampler compaction against the independent CA23 decoder."""
from pathlib import Path
path=Path(__file__).with_name('manet-z84-integration.py')
src=path.read_text()
def edit(old,new):
    global src
    assert src.count(old)==1,old
    src=src.replace(old,new)
edit('ca23_done==20','ca23_done==23')
edit('c23_sent==20','c23_sent==23')
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r"""
    assert(!c41_consume(bottom,bottom,top,828));mapped=0;
    struct c50_tag old76=c50_current;
    unsigned was76=zc_group;
    struct c40_vertex small[4]={{.w=1},{.x=400,.w=1,.uv={1,0}},
      {.x=400,.y=47,.w=1,.uv={1,1}},{.y=47,.w=1,.uv={0,1}}};
    for(unsigned p=2;p<=4;p++){
        stamp+=50000;c56_base[p-1]=stamp-20000;zc_group=p==4?2:1;c76_held=p;
        c50_current=(struct c50_tag){.task=46,.polygon=100+p,.image=(uintptr_t)out,.pitch=420*4,.height=47,.width=400};
        assert(c76_open(&c50_current,small,4,state) && c50_current.scale76);
        assert(!c76_span(out+390,out+390,top,11));
        assert(!c76_span(out,out,out+500,64));
        for(unsigned y=0;y<47;y++){
            uint32_t *d=out+y*420;
            for(unsigned i=0;i<420;i++){
                fast[i]=(i<7 || i>=394)?0:(y==1?0xff444444:0x90404040);
                d[i]=y==2?0:0xff212121;
                expect[y*420+i]=oracle(fast[i],d[i]);
            }
            c58_over(d,d,fast,192);c58_over(d+192,d+192,fast+192,208);
            memset(fast,0xab,420*4);
        }
        c76_finish(c50_current);
        assert(!memcmp(out,expect,420*47*4));
        struct c76_stats s=c76_phase[p];
        assert(s.jobs==1 && s.ok==1 && s.mixed==45*387 && s.used==s.mixed && s.zoom==s.used);
        assert(s.intermediate==s.used && s.clear==387 && s.solid==387 && !s.cpu && !s.stale);
    }
    assert(!c76_open(&c50_current,small,4,state));
    assert(c77_slot(0,0)==0 && c77_slot(0,17000)==1 && c77_slot(0,47000)==2);
    assert(c77_slot(1,59999)==0 && c77_slot(1,60000)==1 && c77_slot(1,90000)==2);
    assert(c77_slot(15,665000)==1 && c77_slot(16,999999)==0);
    stamp+=50000;c50_current.polygon++;
    assert(c76_open(&c50_current,small,4,state));
    for(unsigned i=0;i<100;i++)fast[i]=0x88123456;
    assert(c76_span(out,out,fast,100));
    assert(c76_span(out,out,fast,100));
    c76_held=0;c76_finish(c50_current);
    assert(c76_phase[4].cpu==200 && c76_phase[4].conflict==1 && !c23_gate);
    assert(out[1]==oracle(fast[1],oracle(fast[1],0xff212121)));
    zc_group=was76;c50_current=old76;
    puts("PASS three scaled intermediates, row padding, scratch reuse, clipped edges, overlap and lift fallback");
""")
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
