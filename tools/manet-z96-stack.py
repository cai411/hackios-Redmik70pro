"""Exercise ordered 828-wide overlays with the existing CA23 mock decoder."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-integration.py')
src=path.read_text().replace('z85-final-parts','z96-final-parts').replace('manet-z85-user.py','manet-z96-user.py')
def edit(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
edit('ca23_done==20','ca23_done==25')
edit('c23_sent==20','c23_sent==25')
edit("edit('out/z23-parts','out/z96-final-parts')", """edit('out/z23-parts','out/z96-final-parts')
edit('#include <unistd.h>','#include <unistd.h>\\n#include <sys/wait.h>')
edit('    if(fault==1)r->fence++;','''    if(fault==1)r->fence++;
    if(fault==3){
        assert(r->width==816 && r->height>8);
        ((uint32_t*)(uintptr_t)r->output)[816*7+15]^=1;
    }''')""")
edit('    assert(!c41_consume(bottom,bottom,top,828));mapped=0;',r'''
    assert(!c41_consume(bottom,bottom,top,828));mapped=0;
    {
        struct z22_view v={.inv=1,.qy=332*256,.key={.w=161,.h=342,.lx=(161u<<16)-1,
            .ly=(342u<<16)-1,.weight=0x3f800000,.maxx=0x3f800000,.x=204800,.dx=16384}};
        struct za_strip a={.io={.input=(uintptr_t)top,.output=(uintptr_t)out,.tag=1}},b=a;
        assert(!za_plan(&a,&v,256) && a.io.rows<64);
        assert(!c96_plan(&b,&v,256) && b.io.rows>=240 && c96.shifted==1);
        assert(b.top<a.top && za_line(&b,v.qy)>=0 && ca22_valid(&b.io));
        for(unsigned i=0;i<a.io.rows;i++){
            int q=a.top*256+(int)z22_axis(i,a.io.rows,a.io.y0,a.io.y1,a.io.height);
            if(q>=0 && q<=341*256 && za_line(&a,q)>=0)assert(za_line(&b,q)>=0);
        }
        v.qy=0;assert(!c96_plan(&b,&v,256) && b.io.rows==256 && c96.shifted==1);
        v.key.dx=0;assert(c96_plan(&b,&v,256));
        puts("PASS 161x342 tail strip backfill, preserved previous rows, top edge and invalid step");
    }
    {
        struct z22_view v={.inv=1,.qy=768,.key={.w=512,.h=128,.lx=(512u<<16)-1,
            .ly=(128u<<16)-1,.weight=0x3f800000,.maxx=0x3f800000,.x=65536,.dx=65536}};
        struct c78_lane lane={.kind=0,.strip={.key=v.key,.n=128}};
        assert(!c95_repeated(&v,0,128,1));
        v.qy+=256;assert(!c95_repeated(&v,0,128,1));
        v.qy-=256;assert(c95_repeated(&v,0,128,2) && c95.cross==1);
        assert(c95_geometry(&lane,&v,0,128));
        v.key.maxx=0x3f000000;
        assert(c95_geometry(&lane,&v,0,128) && c95.canonical==1);
        v.key.maxx=0x3e000000;
        assert(!c95_geometry(&lane,&v,0,128) && c95.axis==1);
        v.key=lane.strip.key;v.key.w++;
        assert(!c95_geometry(&lane,&v,0,128) && c95.shape==1);
        assert(!c95_geometry(&lane,&v,1,128) && c95.kind==1);
        assert(!c95_geometry(&lane,&v,0,127) && c95.width==1);
        uint32_t source[128]={0},dest[128]={0};float coeff[20]={0};coeff[19]=3;
        for(unsigned j=0;j<19;j++)c95_matrix(dest,source,128,coeff,matrix59);
        assert(c95_hits==2 && !c94_hits && dest[1]==3);
        source[1]=9;c95_matrix(dest,source,128,coeff,matrix59);assert(dest[1]==12);
        puts("PASS recurring texture row, distinct dimensions, exact Q8 clamps and isolated left matrix cache");
    }
    {
        c94_result(4,1,6169);assert(!c94_ready(4,6169));
        c94_result(4,1,1510);assert(!c94_ready(4,6169));
        c94_result(4,1,1470);assert(c94_ready(4,6169) && !c94_ready(4,8001));
        c94_result(4,0,1300);assert(!c94_ready(4,6169));
        uint32_t inp[128]={0},got[128]={0};float m[20]={0};m[19]=1;
        for(unsigned j=0;j<19;j++)c94_matrix(got,inp,128,m,matrix59);
        assert(c94_hits==2 && c94_audits==16 && got[67]==1);
        inp[67]=37;c94_matrix(got,inp,128,m,matrix59);assert(got[67]==38);
        m[19]=2;c94_matrix(got,inp,128,m,matrix59);assert(got[67]==39);
        c94_matrix(inp,inp,128,m,matrix59);assert(inp[67]==39 && !c94_bad);
        puts("PASS slow packet cooldown, audit and right swipe matrix changes");
    }
    {
        uint32_t a[840],b[840];
        for(unsigned i=0;i<840;i++){
            a[i]=(i*93u%256u)<<24;b[i]=(i%7?0xff000000u:0u);
        }
        for(unsigned off=0;off<4;off++)for(unsigned n=0;n<=828;n++){
            unsigned count=0;
            for(unsigned i=off;i<off+n;i++)count+=a[i] && a[i]<0xff000000u && (b[i]>>24);
            assert(c23_overlap(a+off,b+off,n)==count);
        }
        struct c93_probe q={.first=~(uint64_t)0};
        c93_enter(&q,31);c93_enter(&q,20);c93_enter(&q,24);
        c93_leave(&q,41);c93_leave(&q,71);c93_leave(&q,70);
        c93_join(&q,2,11,85);
        assert(c93_totals[2].lead==9 && c93_totals[2].span==51 && c93_totals[2].tail==14);
        c93_join(&q,2,21,85);assert(c93_totals[2].jobs==1);
        puts("PASS vector transparency all lengths, worker endpoints in reverse order");
    }
    struct c50_tag old90=c50_current;
    unsigned group90=zc_group;
    uint32_t *base90=c23_base,*dst90=c23_dst;
    stamp+=100000;c56_base[3]=stamp-20000;zc_group=2;c76_held=4;
    struct c50_tag t90={.polygon=700,.task=410,.image=(uintptr_t)out,.width=828,.height=1792,.pitch=3312};
    assert(c90_target(&t90));
    t90.desktop=1;assert(!c90_target(&t90));t90.desktop=0;
    t90.pitch=3328;assert(!c90_target(&t90));t90.pitch=3312;
    t90.height=1793;assert(!c90_target(&t90));t90.height=1792;
    for(unsigned j=0;j<828*100;j++)expect[j]=out[j]=0xff132422;
    for(unsigned layer=0;layer<4;layer++){
        if(layer==2)stamp+=132000;
        t90.polygon++;t90.task++;
        if(layer==1){
            struct c40_vertex tiny[4]={{.w=1},{.x=32,.w=1},{.x=32,.y=32,.w=1},{.y=32,.w=1}};
            c90_last.phase=2;assert(!c91_intersects(tiny,4));
            tiny[2].y=tiny[3].y=64;assert(c91_intersects(tiny,4));
            c90_last.phase=4;
            struct c40_vertex disjoint[4];
            memcpy(disjoint,quad,sizeof(disjoint));
            for(unsigned j=0;j<4;j++)disjoint[j].y+=200;
            assert(!c76_open(&t90,disjoint,4,state) && c91_stats[4].skip==1);
            t90.pitch=3328;assert(!c76_open(&t90,quad,4,state));t90.pitch=3312;
            out[829]^=0x100;expect[829]^=0x100;
        }
        assert(c76_open(&t90,quad,4,state));
        assert(c90_phase==4 && c90_follow==(layer&1));
        c50_current=t90;
        for(unsigned j=0;j<100;j++){
            unsigned y=layer==3?99-j:j;
            uint32_t *d=out+828*y;
            for(unsigned x=0;x<828;x++){
                fast[x]=0x80201008u+((layer>>1)<<12)+(x%16);
                expect[828*y+x]=oracle(fast[x],expect[828*y+x]);
            }
            for(unsigned x=0,k=layer==3?138:207;x<828;x+=k){
                c58_over(d+x,d+x,fast+x,k);
                memset(fast+x,0,k*4);
            }
        }
        if(layer==3){
            pid_t child=fork();
            assert(child>=0);
            if(!child){
                fault=3;
                assert(!c76_finish(t90));
                assert(c23_closed && c23_bad==1 && !c23_gate && !c90_rotate);
                assert(!memcmp(out,expect,828*100*4) && c76_phase[4].cpu==82800);
                assert(c23_base==base90 && c23_dst==dst90 && !c90_last.phase);
                assert(!c76_open(&t90,quad,4,state));
                _exit(0);
            }
            int status=0;
            assert(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0);
            puts("PASS corrupted rotating audit row, all 82800 pixels recovered and admission closed");
        }
        assert(c76_finish(t90));
        assert(!memcmp(out,expect,828*100*4));
        assert(!c23_gate && !c90_phase && !c90_rotate && c23_base==base90 && c23_dst==dst90);
    }
    struct c90_stat s90=c90_stat[4];
    assert(s90.jobs==4 && s90.ok==4 && s90.applied==4*82800 && s90.mixed==s90.applied);
    assert(s90.pairs==2 && s90.follow==2 && s90.peak==2 && s90.chain==2);
    assert(s90.linked==2*82800-207 && c91_stats[4].remap==82800 && s90.front>=82800);
    assert(s90.full==2 && s90.check<s90.area && s90.check>s90.area/2);
    assert(s90.area==s90.staged+s90.tail);
    assert(!c90_recent(&t90,4,(unsigned)stamp));
    t90.task++;t90.polygon++;
    assert(!c90_recent(&t90,4,(unsigned)stamp+12000));
    assert(!c90_recent(&t90,2,(unsigned)stamp));
    c23_count=1;
    memset(c23_src,0,1024);memset(c23_base,0,1024);
    c23_pending=1;assert(!c90_recent(&t90,4,(unsigned)stamp));c23_pending=0;
    c74_saved=1;assert(!c90_recent(&t90,4,(unsigned)stamp));c74_saved=0;
    assert(c90_recent(&t90,4,(unsigned)stamp));
    t90.scale76=0;
    assert(c76_open(&t90,quad,4,state) && c90_follow);
    c50_current=t90;
    for(unsigned y=0;y<5;y++){
        for(unsigned x=0;x<828;x++){
            fast[x]=0x80502011;
            expect[y*828+x]=oracle(fast[x],expect[y*828+x]);
        }
        assert(c76_span(out+y*828,out+y*828,fast,828));
    }
    assert(c76_finish(t90) && !c23_count && !c23_gate);
    assert(!memcmp(out,expect,828*100*4));
    assert(c90_stat[4].peak==3 && c90_stat[4].linked==s90.linked+4140);
    assert(c92_stats[4].partial==1 && c92_stats[4].even==1);
    assert(c92_stats[4].compact==!t90.scale76);
    t90.task++;t90.polygon++;
    assert(!c76_open(&t90,quad,4,state));
    puts("PASS partial batch, even follow, third layer, live output and cooldown");
    {
        pid_t child=fork();
        assert(child>=0);
        if(!child){
            stamp+=100000;
            assert(c76_open(&t90,quad,4,state) && c94_limit==C94_LIMIT);c50_current=t90;
            for(unsigned i=0;i<828;i++)fast[i]=0x80201008;
            for(unsigned y=0;y<256;y++){
                uint32_t *d=out+828*y;
                for(unsigned x=0;x<828;x++)d[x]=0xff132422;
                int handled=c76_span(d,d,fast,828);
                if(!handled)for(unsigned x=0;x<828;x++)d[x]=oracle(fast[x],d[x]);
            }
            assert(c76_count==C94_LIMIT/828*828 && c94_clipped);
            assert(c76_finish(t90) && c94_limits==1);
            for(unsigned i=0;i<256*828;i++)assert(out[i]==oracle(0x80201008,0xff132422));
            stamp+=200000;t90.task++;t90.polygon++;
            assert(c76_open(&t90,quad,4,state) && c94_limit==C76_W*CA23_HEIGHT);
            _exit(0);
        }
        int status=0;
        assert(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0);
        puts("PASS bounded staging, overflow rows and full capacity restoration");
    }
    stamp+=100000;
    assert(c76_open(&t90,quad,4,state));c50_current=t90;
    for(unsigned i=0;i<96;i++)fast[i]=0x80123310;
    assert(c76_span(out,out,fast,96));out[0]^=2;uint32_t newer=out[0];
    c76_held=0;assert(!c76_finish(t90));
    assert(out[0]==newer && c76_phase[4].stale==1 && !c23_gate && !c90_phase);
    c50_current=old90;zc_group=group90;
    puts("PASS 828 upstream four layers, changed background, row reorder, exact fallback, expiry and restored handles");
''')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
