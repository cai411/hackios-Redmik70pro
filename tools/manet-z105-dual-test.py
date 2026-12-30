"""Drive the staged CA22 sampler through two asynchronous same-key jobs."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-sample-test.py')
src=path.read_text().replace('src=path.read_text()',"""src=path.read_text().replace('z85-final-parts','z105-final-parts').replace('manet-z85-user.py','manet-z105-user.py')""")
i=src.index('    for(unsigned i=0;i<n;i++){')
j=src.index('}\nstatic uint32_t dispatch72',i)
src=src[:i]+'''    unsigned y=z22_word(sd+60)>>16;
    for(unsigned i=0;i<n;i++)d[i]=y<800?0xff881122u:0xff99aa55u;
'''+src[j:]
i=src.index('    for(unsigned m=0;m<2;m++){')
j=src.index('    fill(828,1792);',i)
src=src[:i]+r'''
    {
        uint8_t desc[128]={0},info[64]={0};
        uint8_t *data=(uint8_t *)top,*p=info;
        uint64_t stride=828*4;
        unsigned bounds[]={828,1792,(828u<<16)-1,(1792u<<16)-1};
        unsigned pos[]={43690,87381,0};
        memcpy(desc,&p,8);memcpy(desc+52,pos,12);
        memcpy(info,&data,8);memcpy(info+16,&stride,8);memcpy(info+24,bounds,16);
        for(unsigned i=0;i<828*1792;i++)top[i]=i<828*800?0xff881122u:0xff99aa55u;
        stamp+=500000;c76_held=4;c24_touch_until=0;zc_group=2;
        for(unsigned s=0;s<2;s++){
            unsigned y=(s?1104:204)*65536+32768;
            memcpy(desc+60,&y,4);
            for(unsigned pass=0;pass<3;pass++)assert(!c78_sample(1,reference78,desc,621,out,0) && !pending);
            if(s){
                assert(c97_hold && !c78_sample(1,reference78,desc,621,out,0) && !pending);
                stamp+=34000;
                assert(!c78_sample(1,reference78,desc,220,out,0) && !pending);
                assert(!c78_sample(1,reference78,desc,621,out,0) && !pending && c105_defer);
                stamp+=167000;
            }
            assert(!c78_sample(1,reference78,desc,621,out,0) && pending && c23_gate);
            pending(c78_lanes+2*s);pending=NULL;
            assert(!c23_gate && c78_lanes[2*s].ready);
            assert(c78_sample(1,reference78,desc,621,out,0) && reference_calls78==s+1);
        }
        assert(c97.paired==1 && c97.distinct>300 && c105_pair && !c105_compact && c105_age>=200000);
        for(unsigned i=0;i<10;i++){
            unsigned row=i%2?1104:204,y=row*65536+32768;
            memcpy(desc+60,&y,4);memset(out,0,4*622);
            assert(c78_sample(1,reference78,desc,621,out,0) && reference_calls78==2);
            assert(out[621]==0 && !memcmp(out,top+row*828,621*4));
            top[row*828+331]^=1;
            assert(!c78_sample(1,reference78,desc,621,out,0));
            top[row*828+331]^=1;
        }
        assert(c97.uses[0]==5 && c97.uses[1]==5 && c78_stats[4][0].stale==10);
        c76_held=0;
        puts("PASS 621 same geometry alternates both GPU strips, rejects stale rows and decoy width");
    }
'''+src[j:]
src=src.replace('ca22_submitted==4 && ca22_done==4','ca22_submitted==2 && ca22_done==2')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))

# Start again with the same first job. A repeated compact row should beat
# the band at 34 ms and keep both source taps under live validation.
i=src.index('                stamp+=167000;')
j=src.index('        c76_held=0;',i)
src=src[:i]+r'''
                uint8_t sd[128]={0},inf[64]={0},*ptr=inf;
                unsigned b[]={200,220,(200u<<16)-1,(220u<<16)-1};
                unsigned row[]={32768,65536,140*65536+49152};
                uint64_t pitch=200*4;
                memcpy(sd,&ptr,8);memcpy(sd+52,row,12);
                memcpy(inf,&data,8);memcpy(inf+16,&pitch,8);memcpy(inf+24,b,16);
                for(unsigned pass=0;pass<6;pass++)assert(!c78_sample(2,reference78,sd,196,out,0) && !pending);
                for(unsigned pass=0;pass<3;pass++)assert(!c78_sample(2,reference78,sd,200,out,0) && !pending);
                assert(!c78_sample(2,reference78,sd,200,out,0) && pending && c23_gate);
                pending(c78_lanes+2);pending=NULL;
                assert(!c23_gate && c105_compact && !c105_pair && !c97.paired);
                assert(c105_age>=33334 && c105_age<200000 && c78_lanes[2].strip.top==0);
                assert(c78_sample(2,reference78,sd,200,out,0) && reference_calls78==2);
                memset(out,0,201*4);
                assert(c78_sample(2,reference78,sd,200,out,0) && reference_calls78==2);
                assert(!out[200] && !memcmp(out,top+140*200,200*4));
                for(unsigned tap=140;tap<=141;tap++){
                    top[200*tap+67]^=1;
                    assert(!c78_sample(2,reference78,sd,200,out,0) && !pending);
                    top[200*tap+67]^=1;
                }
                y=204*65536+32768;memcpy(desc+60,&y,4);
                assert(c78_sample(1,reference78,desc,621,out,0) && reference_calls78==2);
                assert(c97.uses[0]==1 && c97.uses[1]==1 && c78_stats[4][0].stale==2);
                break;
            }
            assert(!c78_sample(1,reference78,desc,621,out,0) && pending);
            pending(c78_lanes);pending=NULL;
            assert(c78_sample(1,reference78,desc,621,out,0) && reference_calls78==1);
        }
'''+src[j:]
src=src.replace('621 same geometry alternates both GPU strips, rejects stale rows and decoy width',
                '621 retained with 200x220 filtered second slot, source taps and width checked')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
