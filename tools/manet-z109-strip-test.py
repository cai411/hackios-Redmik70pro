"""Exercise the real staged CA22 packet on all three packed bands."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-sample-test.py')
src=path.read_text().replace('src=path.read_text()',"""src=path.read_text().replace('z85-final-parts','z109-final-parts').replace('manet-z85-user.py','manet-z109-user.py')""")
i=src.index('    for(unsigned i=0;i<n;i++){')
j=src.index('}\nstatic uint32_t dispatch72',i)
src=src[:i]+r'''
    unsigned y=z22_word(sd+60)>>16;
    const uint8_t *info=z22_ptr(sd);
    const uint32_t *base=(const uint32_t*)z22_ptr(info);
    for(unsigned i=0;i<n;i++){
        unsigned a=base[y*623+255+i]&255,b=base[(y+1)*623+255+i]&255;
        d[i]=0xff000000u+((a*3+b)/4)*0x010101u;
    }
'''+src[j:]
i=src.index('    for(unsigned m=0;m<2;m++){')
j=src.index('    fill(828,1792);',i)
src=src[:i]+r'''
    {
        uint8_t sd[128]={0},info[64]={0};
        uint8_t *data=(uint8_t *)top,*p=info;
        uint64_t pitch=623*4;
        unsigned bounds[]={623,1346,(623u<<16)-1,(1346u<<16)-1};
        unsigned pos[]={255*65536+32768,65536,204*65536+49152};
        memcpy(sd,&p,8);memcpy(sd+52,pos,12);
        memcpy(info,&data,8);memcpy(info+16,&pitch,8);memcpy(info+24,bounds,16);
        for(unsigned y=0;y<1346;y++)for(unsigned x=0;x<623;x++)
            top[623*y+x]=0xff000000u+((y*7+x*13)%63)*4*0x010101u;
        stamp+=500000;c76_held=4;c56_phase=4;c24_touch_until=0;zc_group=2;
        struct z22_view v={0};
        assert(c78_view(&v,sd,256,out,1));
        struct c109_group sim={.span={{20,50,256},{10,30,256},{40,60,256},{60,70,0}}};
        c109_join(&sim,2);
        assert(c109_work[2].peak==2 && c109_work[2].multi==20 && c109_work[2].active==60);
        assert(c109_work[2].duration==80 && c109_work[2].parts==3 && c109_work[2].covered==768);
        sim.overflow=1;c109_join(&sim,2);assert(c109_work[2].overflow==1);
        memset(c109_work,0,sizeof(c109_work));
        assert(!c109_recur(&v,1,256,100000,100000,9,0,1));
        assert(!c109_recur(&v,1,256,103999,100000,10,0,1));
        assert(c109_recur(&v,1,256,104000,100000,10,0,1) && c109.changed==1);
        v.qy++;assert(!c109_recur(&v,1,256,120000,100000,10,0,1));v.qy--;
        memset(&c109,0,sizeof(c109));memset(c109_hist,0,sizeof(c109_hist));
        puts("PASS interval union, parallel lifetime, clipped shapes, delayed admission and phase key");
        assert(c106_candidate(&v,1,256,1) && !c106_candidate(&v,1,255,0));
        assert(!c106_candidate(&v,0,256,1) && !c106_candidate(&v,3,256,1));
        assert(c106_candidate(&v,1,256,0));
        v.key.w=511;assert(!c106_candidate(&v,1,256,0) && c106_candidate(&v,2,256,0));
        v.key.w=623;v.key.h=192;assert(!c106_candidate(&v,1,256,0));
        v.key.h=193;v.qy=192*256+64;assert(!c106_candidate(&v,1,256,0));
        v.qy-=256;v.y=191*65536+49152;
        struct za_strip plan={.io={.input=(uintptr_t)top,.output=(uintptr_t)out,.tag=1}};
        assert(c106_candidate(&v,1,256,0) && !c106_plan(&plan,&v) && plan.top==0 && plan.io.rows==64);
        v.qy=0;assert(!c106_candidate(&v,1,256,0));
        v.key.h=1346;v.qy=1344*256+64;v.y=1344*65536+49152;
        assert(!c106_plan(&plan,&v) && plan.top==577 && c106_line(&plan,&v,0)==767);
        unsigned task109=c50_current.task;c50_current.task=627;
        for(unsigned i=0;i<4;i++)assert(!c78_sample(1,reference78,sd,256,out,0) && !pending);
        assert(c109.cold && c109.blocked && !c108_pending && !c106_repeat);
        stamp+=16668;
        assert(!c78_sample(1,reference78,sd,256,out,0xffffffffu) && pending && c23_gate);
        assert(c107p.selected_flag && c107p.flagged && c107p.phase && c107p.bounds && c107p.small);
        struct c78_lane *l=c78_lanes;
        assert(l->packed && l->strip.io.height==257 && l->strip.top==76);
        pending(l);pending=NULL;
        assert(!c23_gate && l->ready && c106_selected==1);
        assert(c109.later && c78_view(&v,sd,256,out,1));
        v.key.h=900;assert(c109_geometry(l,&v,1,256) && c109.adapt);
        v.key.h=205;assert(!c109_geometry(l,&v,1,256));
        v.key.h=900;v.key.w=511;assert(!c109_geometry(l,&v,1,256));
        v.key.w=623;v.key.x++;assert(!c109_geometry(l,&v,1,256));
        bounds[1]=900;bounds[3]=(900u<<16)-1;memcpy(info+24,bounds,16);
        c50_current.task=task109;
        for(unsigned b=0;b<3;b++)for(unsigned j=0;j<=255;j+=255){
            unsigned row=76+b*256+j,y=row*65536+49152;
            memcpy(sd+60,&y,4);
            uint32_t oracle[256];reference78(sd,256,oracle,0);reference_calls78--;
            assert(c78_sample(1,reference78,sd,256,out,0));
            memset(out,0,257*4);
            assert(c78_sample(1,reference78,sd,256,out,0));
            assert(!memcmp(out,oracle,1024) && out[256]==0);
            for(unsigned tap=0;tap<2;tap++){
                unsigned idx=(row+tap)*623+255+131;
                top[idx]^=1;
                assert(!c78_sample(1,reference78,sd,256,out,0));
                top[idx]^=1;
            }
            assert(c78_sample(1,reference78,sd,256,out,1));
            assert(!memcmp(out,oracle,1024));
            y+=256;memcpy(sd+60,&y,4);assert(!c78_sample(1,reference78,sd,256,out,0));
        }
        assert(reference_calls78==6 && c78_stats[4][0].diff==0 && c78_stats[4][0].uses==12);
        for(unsigned i=0;i<3;i++)assert(c106_verified[i]==2 && c106_used[i]==4 && c106_stale[i]==4);
        c76_held=0;c56_phase=0;
        puts("PASS 3x256 packed texture, exact edges, both taps, source change, fractional shift, flags");
    }
'''+src[j:]
src=src.replace('ca22_submitted==4 && ca22_done==4','ca22_submitted==1 && ca22_done==1')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
