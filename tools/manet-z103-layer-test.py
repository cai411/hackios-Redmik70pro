"""Real staged intermediate layer path, with a simulated CA23 queue."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-integration.py')
src=path.read_text().replace('z85-final-parts','z103-final-parts').replace('manet-z85-user.py','manet-z103-user.py')
def edit(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
edit('ca23_done==20','ca23_done==22')
edit('c23_sent==20','c23_sent==22')
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r'''
    assert(!c41_consume(bottom,bottom,top,828));mapped=0;
    {
        struct c50_tag prior=c50_current;
        unsigned group=zc_group,held=c76_held;
        struct c50_tag tag={.task=345,.polygon=590,.image=(uintptr_t)bottom,
            .width=828,.height=1792,.pitch=3312};
        c76_held=4;zc_group=2;stamp+=100000;
        assert(!c100_open(&tag,quad,3));tag.pitch=3328;
        assert(!c100_open(&tag,quad,4));tag.pitch=3312;
        tag.desktop=1;assert(!c100_open(&tag,quad,4));tag.desktop=0;
        /* Check exact non-blending identities, then an actual expired job. */
        for(unsigned scenario=0;scenario<3;scenario++){
            struct c100_stats saved=c100;
            unsigned before=c23_sent;
            tag.polygon++;c76_held=4;
            assert(c100_open(&tag,quad,4));c50_current=tag;
            unsigned actual=0;
            for(unsigned y=0;y<1792;y++){
                uint32_t *row=bottom+828*y;
                for(unsigned x=0;x<828;x++){
                    row[x]=scenario==0?0:0xff202020;
                    fast[x]=scenario==1?0xff123456:0x80112233;
                    expect[828*y+x]=oracle(fast[x],row[x]);
                }
                assert(c100_span(tag,row,row,fast,828));
                actual+=c100_rows[y].run[0].mixed&C88_COUNT;
            }
            assert(!c100_abort && c101_now->covered==828*1792);
            assert(actual==(scenario==2?828*1792:0));
            if(scenario==2)c76_held=0;
            assert(!c100_finish(tag) && !c23_gate && !c100_owner && before==c23_sent);
            assert(c100.candidates==1 && c100.armed==1 && !c100.empty &&
                   c100.peak==828*1792 && !c100.mixed && c100.invalid==(scenario==2) &&
                   !c100.submitted && !c100.applied && c100.replay==(scenario==2?828*1792:0) && !c100.stale);
            assert(!memcmp(bottom,expect,828*1792*4));
            assert(c101_now->reason==(scenario==2?R101_RELEASE:R101_DIRECT));
            assert(c101_now->overlap==actual && c101_direct==(scenario!=2));
            assert(c101_now->clear==(scenario==0?828*1792:0));
            assert(c101_now->opaque==(scenario==1?828*1792:0));
            c101_direct=0;c100=saved;c76_held=4;
        }
        puts("PASS distinct z103 outcomes for clear background, opaque foreground and expired gesture with full overlap");
        assert(c100_open(&tag,quad,4));c50_current=tag;
        for(unsigned i=0;i<828;i++)fast[i]=0x80112233;
        uint32_t original=bottom[500];
        c58_over(bottom+500,bottom+500,fast,100);
        memset(fast,0,sizeof(fast));
        assert(!c100_finish(tag) && bottom[500]==oracle(0x80112233,original) && c100.replay==100);
        tag.polygon++;
        assert(c100_open(&tag,quad,4));c50_current=tag;
        for(unsigned i=0;i<828;i++)fast[i]=0x80334455;
        c58_over(bottom,bottom,fast,100);
        bottom[83]^=1;uint32_t newer=bottom[83];
        assert(!c100_finish(tag) && c100.stale==1 && bottom[83]==newer);
        tag.polygon++;
        assert(c100_open(&tag,quad,4));c50_current=tag;
        c58_over(bottom,bottom,fast,40);
        assert(!c100_span(tag,bottom+15,bottom+15,fast,21) && c100_abort);
        assert(!c100_finish(tag) && !c23_gate && c100.replay==140);
        unsigned jobs=c70_done;
        for(unsigned i=0;i<828*1792;i++)bottom[i]=expect[i]=0xff101820;
        bottom[828*1792]=0xbaaad00d;
        uint32_t ext[207];
        for(unsigned layer=0;layer<2;layer++){
            tag.task++;tag.polygon++;
            assert(c100_open(&tag,quad,4));c50_current=tag;
            for(unsigned k=0;k<1792;k++){
                unsigned y=1791-k;
                for(unsigned j=0;j<4;j++){
                    unsigned offset=y*828+((j+2)%4)*207;
                    for(unsigned i=0;i<207;i++){
                        fast[i]=0x80445511u+(layer<<8)+(i%15)+(y%3);
                        if(layer && j==0)fast[i]=0;
                        ext[i]=0xff332211;
                        expect[offset+i]=oracle(fast[i],layer && j==1?ext[i]:expect[offset+i]);
                    }
                    c58_over(bottom+offset,layer && j==1?ext:bottom+offset,fast,207);
                    memset(fast,0,207*4);
                }
            }
            assert(c100_finish(tag) && c100.applied==layer+1 && !c23_gate && !c100_owner);
            assert(c101_now->external==layer*207*1792 && c101_now->blank==layer*207*1792);
            assert(!memcmp(bottom,expect,828*1792*4) && bottom[828*1792]==0xbaaad00d);
        }
        assert(c70_done==jobs+2 && c100.peak==828*1792 && c100.mixed==7*207*1792);
        assert(!c100_open(&tag,quad,4) && !c23_gate);
        c76_held=held;zc_group=group;c50_current=prior;
        puts("PASS 2 contiguous 828x1792 intermediate layers, all pixels, pitch guards, stale, incomplete, overlap and scratch expiry");
    }
''')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
