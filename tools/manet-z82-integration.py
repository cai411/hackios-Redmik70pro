"""Exercise staged z82 against the z23 packet decoder under ASan/UBSan."""
from pathlib import Path
fixture=Path(__file__).with_name('manet-z23-integration.py')
src=fixture.read_text()
def edit(a,b):
    global src
    if src.count(a)!=1:raise ValueError(a)
    src=src.replace(a,b)
edit('out/z23-parts','out/z82-final-parts')
edit('manet-z23-user.py','manet-z82-user.py')
edit("old.index('static bool zb_partial(')","old.index('static bool zd_change(')")
edit('#include "manet-z23-client.inc"','#include "manet-z23-client.inc"\n#include "manet-z24-client.inc"')
edit('ca23_done==6','ca23_done==20')
edit('assert(c23_sent==6);','assert(c23_sent==20);')
edit('c23_dump();free(c23_src);free(c23_cache);','c23_dump();c24_dump();free(original);free(extra);free(c32_work.f);free(c23_cache);')
edit('void drive(void){',r'''static uint32_t dispatch72(const uint32_t *a,const uint32_t *b,uint32_t *d){
    struct ca23_req r=c23_request;
    assert(r.front==(uintptr_t)a && r.back==(uintptr_t)b && r.output==(uintptr_t)d);
    assert(r.width==828 && r.height==1792 && r.pitch==832 && c72_current);
    assert(!submit(&r));
    return r.fence;
}
void drive(void){''')
edit('    c23_init();',r"""    c24_touch_until=116667;c56_arm(4);
    c56_range(0,163000,165000);c56_range(1,1123000,1300000);
    c56_range(2,99000,101000);c56_range(3,1124000,1124001);
    assert(c56_grid[3][0][0]==(1ULL<<63) && c56_grid[3][0][1]==3);
    assert(c56_grid[3][4][0]==(1ULL<<63) && !c56_grid[3][4][1]);
    assert(c56_grid[3][1][15]==(1ULL<<63) && !c56_grid[3][2][0] && !c56_grid[3][3][15]);
    c56_phase=0;c24_touch_until=0;
    assert(!c58_begin());
    c64_track(0);c64_track(~0u);assert(!c64_ids[0]);
    for(unsigned j=1;j<=10;j++){c64_track(j);c64_track(j);}
    for(unsigned j=0;j<8;j++)assert(c64_ids[j]==j+1);
    c64_layer(0x42475241u);c64_layer(0x62336138u);c64_layer(0);
    assert(c64_swap==3 && c64_bgra==1 && c64_deep==1 && c64_other==1 && !c64_last);
    puts("PASS target cap, duplicate filtering and distinct FourCC counters");
    assert(c61_batch_ok(1,0,0,8000));
    assert(!c61_batch_ok(1,1,500,900000));
    assert(!c61_batch_ok(2,1,500,120499));
    assert(c61_batch_ok(2,1,500,120500));
    assert(!c61_batch_ok(2,2,500,120500));
    assert(!c61_batch_ok(2,1,500,200));
    assert(!c61_batch_ok(2,1,0,999999));
    c50_current.task=17;
    assert(c61_temporary(2) && c61_temporary(1) && !c61_temporary(3));
    c24_epoch=14;assert(!c61_temporary(2) && !c61_temporary(1));c24_epoch=0;
    c50_current.desktop=12;
    assert(!c61_temporary(2));
    c50_current=(struct c50_tag){0};
    puts("PASS bounded batch restart and temporary surface filtering");
    assert(c60_target(0.,1000000,999999)==0.);
    assert(c60_target(1.001,1000000,999999)==1.001);
    assert(c60_target(1.030,1000000,960000)==1.030);
    assert(c60_target(1.030,1000000,1000001)==1.030);
    assert(c60_target(1.030,1000000,0)==1.030);
    assert(c60_target(5.,1000000,999999)==5.);
    assert(c60_target(1.030,1000000,999999)==1.0135);
    for(unsigned i=1;i<200000;i++){
        double q=1.0+(double)i/1000000;
        double due60=c60_target(q,1000000,999999);
        assert(due60<=q && due60>1.);
    }
    assert(c60_due(1000000,0,999999,0));
    assert(c60_due(1000000,983333,999999,1));
    assert(!c60_due(1000000,983334,999999,0));
    assert(!c60_due(1000000,0,999999,2));
    assert(!c60_due(1000000,0,983332,0));
    assert(!c60_due(1000000,0,1000001,0));
    puts("PASS monotonic deadlines, expiry, coalescing and slow-flush cutoff");
    uint32_t row59[128]={0},dest59[128]={0};float m59[20]={0};m59[19]=1;
    for(int i=0;i<19;i++)c59_matrix(dest59,row59,128,m59,matrix59);
    assert(c59_hits==2 && !c59_bad && dest59[40]==1);
    row59[40]=5;c59_matrix(dest59,row59,128,m59,matrix59);assert(dest59[40]==6);
    m59[19]=2;c59_matrix(dest59,row59,128,m59,matrix59);assert(dest59[40]==7);
    c50_current.polygon=207;
    c59_sample(0,row59,128);c59_input(row59,128);c59_output(dest59,128);c59_mix(dest59,128);
    assert(c59_full==1 && c59_linked==128);
    c59_sample(0,row59,128);row59[1]++;c59_input(row59,128);assert(!c59_chain.stage);
    c59_sample(0,row59,128);c50_current.polygon++;c59_input(row59,128);assert(!c59_chain.stage);
    c50_current.polygon=0;
    puts("PASS unchanged matrix hits, changed coefficient and interior pixel, chain expiry");
    c23_init();uint32_t *original=c23_src,*extra=c24_work.f;""")
edit('void drive(void){',r"""
#include <pthread.h>
#include "manet-z60-pacing.h"
static void matrix59(uint32_t *d,const uint32_t *s,unsigned long n,const float *m){
    for(unsigned i=0;i<n;i++)d[i]=s[i]+(unsigned)m[19];
}
static void *scope_test(void *ptr){
    c50_current=c50_lookup((uintptr_t)ptr);
    assert(c50_current.task==17 && c50_current.desktop==91);
    assert(c50_current.owner!=(uintptr_t)&c50_worker);
    c50_hit(c50_current.base+3328,828);
    c50_hit(c50_current.base+3312,10);
    return NULL;
}
static unsigned c46_miss;
static void test_ref(const uint8_t *s,unsigned n,uint32_t *d,unsigned f){c46_miss++;}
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
        zc_draw6(out+840*y,bottom+840*y,top+840*y,257);assert(fallback27==y+1);
    }
    assert(pending && c26_scope_jobs==1);
    pending(NULL);pending=NULL;assert(c23_collect());
    stamp+=16667;
    sample(top,0,0,257);sample(bottom,0,0,257);
    zc_draw6(out,bottom,top,257);assert(c26_hits==1 && fallback27==2);
    for(unsigned j=0;j<257;j++)assert(out[j]==oracle(top[j],bottom[j]));
    sample(top,0,0,257);sample(bottom,0,0,257);bottom[1]^=1;
    assert(!c24_pair(top,bottom,out,257));bottom[1]^=1;
    top[5]^=1;top[845]^=1;
    stamp+=50001;
    for(unsigned y=0;y<2;y++){
        unsigned i=840*y;
        sample(top,0,y,257);
        sample(bottom,12,y,55);sample(bottom,90,y,55);
        assert(!c24_pair(top+i,overlay+i,overlay+i,257));
    }
    assert(c28_single_jobs==1 && pending);
    pending(NULL);pending=NULL;assert(c23_collect());
    stamp+=16667;
    sample(top,0,0,257);
    assert(c24_pair(top,overlay,overlay,257));
    assert(c28_single_hits==1 && c28_single_pixels==257);
    for(unsigned i=0;i<257;i++)assert(overlay[i]==oracle(top[i],0x7f112233));
    stamp+=50001;
    for(int y=1;y>=0;y--){
        unsigned i=840*y+17;
        overlay[i+3]^=1; /* force a miss in the previously audited whole image */
        sample(top,17,y,191);
        assert(!c24_pair(top+i,overlay+i,composed+i,191));
    }
    assert(pending && c29_sent==1 && c23_pending==3);
    pending(NULL);pending=NULL;assert(c23_collect() && c29_good==1);
    stamp+=50001;
    sample(top,17,1,191);
    assert(c24_pair(top+857,overlay+857,composed+857,191));
    for(unsigned i=857;i<1048;i++)assert(composed[i]==oracle(top[i],overlay[i]));
    overlay[862]^=1;sample(top,17,1,191);
    assert(!c24_pair(top+857,overlay+857,composed+857,191) && c29_used==1);
    stamp+=50001;
    fill(62,32);
    struct { void *src;uint64_t unused,stride;uint32_t w,h,lx,ly; } desc={
        top,0,3360,62,32,(62u<<16)-1,(32u<<16)-1
    };
    uint8_t sd[68]={0};void *ptr=&desc;memcpy(sd,&ptr,8);
    for(unsigned pass=0;pass<2;pass++){
        for(unsigned y=30;y;y--){
            unsigned args[]={98304,65536,y*65536+32768},i=840*y+1;
            memcpy(sd+52,args,sizeof(args));
            c24_note(2,sd,60,top+i,c26_scope());
            assert(c24_pair(top+i,bottom+i,out+i,60)==pass);
            if(pass)assert(!memcmp(out+i,expect+i,240));
            else if(y>1)assert(!pending);
        }
        if(!pass){assert(pending);pending(NULL);pending=NULL;assert(c23_collect());}
        stamp+=50001;
    }
    assert(c30_jobs==1 && c30_ready==1 && c30_whole==1 && c30_pixels==1800);
    puts("PASS full 60x30 inset coverage, reverse order, byte-checked replay");
    puts("PASS reverse cropped rows, padding, replay and changed accumulator");
    puts("PASS intervening samples, in-place accumulator, complete rectangle, replay");
    puts("PASS independent bucket, expiry, audited replay, stale input");
    puts("PASS 257x2 split rows, odd pitch, first-touch defer, stale input and three-layer replay");
}
void drive(void){""")
edit('#define ioctl io',r"""
#import "manet-z31-abi.h"
static int mapped;
static int io31(int fd,unsigned long k,void *p){
    if(k!=_IOWR('H',52,struct ca31_req))return io(fd,k,p);
    struct ca31_req *r=p;
    if(mapped){
        r->view[0]=(struct ca31_view){(unsigned)mapped,1,0,257,2,3360,0,0};
        r->view[1]=r->view[2]=(struct ca31_view){9,7,1,828,1792,3328,12,5};
        if(mapped==4)r->view[1].serial++;
        if(mapped==5)r->view[2].writers=2;
        if(mapped==42)r->view[0]=(struct ca31_view){42,14,0,828,1792,3360,0,0};
        if(mapped==40 || mapped==42)r->view[1].x=r->view[1].y=0;
    }
    return 0;
}
#define ioctl io31
""")
edit('    fill(257,2);\n    for(unsigned i=0;i<1680;i++)overlay',r"""
    struct c24_row row={.w=257,.h=2,.stride=3360,.depth=1,.src=(uintptr_t)top};
    mapped=2;assert(c31_bind(&row,bottom,bottom,257)==7);
    mapped=3;assert(c31_bind(&row,bottom,bottom,257)==7 && c31_multi==1);
    mapped=4;assert(!c31_bind(&row,bottom,bottom,257));
    mapped=5;assert(!c31_bind(&row,bottom,bottom,257));
    mapped=9;assert(!c31_bind(&row,bottom,bottom,257));
    mapped=0;assert(!c31_bind(&row,bottom,bottom,257));
    puts("PASS output binding, distinct sources, mismatched epochs, multiple writers and missing mapping");
    fill(257,2);
    for(unsigned i=0;i<1680;i++)overlay""")
edit('    fault=1;assert',r"""
    frames();
    fill(828,1792);
    struct ca31_req q={.n=828};
    q.view[0]=(struct ca31_view){5,9,0,828,1792,3328,0,0};
    q.view[1]=q.view[2]=(struct ca31_view){7,13,1,828,1792,3328,0,0};
    for(int y=1791;y>=0;y--){
        q.view[1].y=q.view[2].y=y;
        q.view[0].sid=y<900?5:6;
        assert(!c32_row(&q,top+840*y,bottom+840*y,out+840*y,2));
        if(y)assert(!pending);
    }
    assert(c32_whole==1 && c32_multi && pending);
    pending(NULL);pending=NULL;assert(c23_collect() && c32_ready==1);
    for(unsigned y=0;y<1792;y++){
        q.view[1].y=q.view[2].y=y;
        assert(c32_row(&q,top+840*y,bottom+840*y,out+840*y,2));
        assert(!memcmp(out+840*y,expect+840*y,828*4));
    }
    assert(c32_pixels==828*1792);
    q.view[1].y=q.view[2].y=0;
    top[31]^=1;assert(!c32_row(&q,top,bottom,out,2));top[31]^=1;
    q.view[1].serial++;assert(!c32_row(&q,top,bottom,out,2));
    puts("PASS 828x1792 target, two source IDs, reverse order, full replay, stale pixels and serial");
    q.view[2].serial=q.view[1].serial;
    for(unsigned y=25;y<57;y++){
        q.view[1].y=q.view[2].y=y;
        q.view[1].x=q.view[2].x=16;
        q.n=256;
        unsigned off=y*840+16;
        for(unsigned j=0;j<256;j++)top[off+j]=0xff112233;
        c32_row(&q,top+off,bottom+off,out+off,2);
    }
    unsigned l,t,w,h;
    assert(!c33_choose(&l,&t,&w,&h));
    for(unsigned y=0;y<24;y++){
        q.view[1].y=q.view[2].y=y;
        q.view[1].x=q.view[2].x=16;
        q.n=y==7?64:128;
        unsigned off=y*840+16;
        c32_row(&q,top+off,bottom+off,out+off,2);
    }
    q.view[1].x=q.view[2].x=32;
    top[23*840+32]^=1;
    assert(!c32_row(&q,top+23*840+32,bottom+23*840+32,out+23*840+32,2));
    top[23*840+32]^=1;
    assert(c34_cut==1 && !c34_existing(23*828+144,16));
    q.view[1].x=q.view[2].x=16;
    assert(pending && c32_width==128 && c32_height==16 && c32_y==8 && c32_x==16);
    pending(NULL);pending=NULL;assert(c23_collect());
    assert(c33_area==828*1792+2048 && c32_ready==2);
    assert(c32_row(&q,top+23*840+16,bottom+23*840+16,out+23*840+16,2));
    q.view[1].y=q.view[2].y=7;
    assert(!c32_row(&q,top+7*840+16,bottom+7*840+16,out+7*840+16,2));
    puts("PASS sparse mask, word boundaries, omitted hole and separate replay");
    puts("PASS smaller mixed region preferred over 256x32 opaque rectangle");
    fill(257,2);
    c32_hint=1; mapped=2;c37_left=5;
    struct ca31_req live={.n=191};
    assert(!io31(9,_IOWR('H',52,struct ca31_req),&live));
    c36_note(7,NULL,top,257,NULL);
    struct c36_record *source=c36_find(top+5,191);
    assert(source && source->kind==7);
    c36_note(5,NULL,top+5,191,source);
    assert(c49_drain(2,stamp));
    c24_touch_until=stamp-1;
    assert(c36_live(&live,top+5,bottom+5,bottom+5,2));
    assert(c36_applied==1 && c36_half==1 && c36_matrix==1 && c36_used==191);
    assert(!memcmp(bottom+5,expect+5,191*4));
    assert(!c36_live(&live,top+5,bottom+5,bottom+5,2));
    stamp+=50001;
    assert(!c36_find(top+5,191));
    live.view[1].serial=live.view[2].serial=8;
    uint32_t original_pixel=bottom[5];
    assert(!c36_live(&live,top+5,bottom+5,bottom+5,2));
    assert(c36_reject==1 && c36_applied==1 && bottom[5]==original_pixel);
    c32_hint=0;mapped=0;
    puts("PASS live 191-pixel blend, subspan, matrix provenance, expiry and write serial change");
    c37_left=3;
    c36_note(6,NULL,top,257,NULL);
    c36_note(1,NULL,bottom,257,NULL);
    unsigned old_chain=c37_chain,old_nested=c37_nested;
    c37_before(top+1,bottom+1,128);
    assert(c37_chain==old_chain+1 && c37_nested==old_nested+1);
    top[32]^=1;
    c37_before(top+1,bottom+1,128);
    assert(c37_chain==old_chain+1);
    top[32]^=1;c37_left=0;
    puts("PASS intermediate blend and altered subspan rejection");
    uint32_t zeros[828]={0};
    for(unsigned n=1;n<=828;n++){
        assert(c38_skip(zeros,bottom,bottom,n));
        assert(!c38_skip(zeros,bottom,out,n));
        zeros[n/2]=1;assert(!c38_skip(zeros,bottom,bottom,n));zeros[n/2]=0;
    }
    unsigned skipped=c38_zero;
    zc_draw6(bottom,bottom,zeros,828);
    assert(c38_zero==skipped+1 && !c38_skip(zeros,bottom,bottom,829));
    puts("PASS zero source, all widths, non-premultiplied alpha zero and out-of-place fallback");
    struct c36_record typed={.base=(uintptr_t)top,.kind=7,.stride=3360,.w=257,.h=2};
    mapped=2;
    unsigned pairs_before=c39_pairs;
    c39_query(&typed,bottom,128);
    assert(c39_pairs==pairs_before+1 && c39_kind==7 && c39_focus);
    typed.stride=1024;c39_query(&typed,bottom,128);
    assert(c39_pairs==pairs_before+1);
    mapped=0;
    puts("PASS producer dimensions, row stride and independent destination");
    uint8_t state[320]={0},ctx[0xb00]={0},sw[512]={0};
    uint8_t *ctxp=ctx,*swp=sw;
    memcpy(state,&ctxp,8);memcpy(ctx+16,&swp,8);
    int bounds[4]={0,828,0,1792},clip[4]={0,0,828,1792};
    memcpy(ctx+0xa60,bounds,16);memcpy(state+0x110,clip,16);
    uintptr_t buffer=(uintptr_t)bottom;memcpy(ctx+0xa38,&buffer,8);
    state[0x124]=3;
    for(unsigned i=0;i<2;i++){
        float affine[]={2,3,4,5};
        memcpy(sw+0x60+16*i,affine,16);
        sw[0x90+2*i]=1;
        uintptr_t im=0x2000+16*i;
        memcpy(sw+0xb0+8*i,&im,8);
        c40_bind((uintptr_t)ctx,im,im+128);
        memcpy(state+8+i*88+24,clip+2,8);
    }
    struct c40_vertex vertices[3]={{.x=9,.y=7,.w=1,.uv={2,3,4,5}},{.w=1},{.w=2}};
    mapped=40;c40_context=(uintptr_t)ctx;c40_task=17;
    assert(c40_capture(vertices,3,state)==1);
    assert(c40_links==2 && c40_records[0].task==17 && c40_records[0].perspective);
    assert(c40_records[0].uv[0][0][0]==8 && c40_records[0].uv[1][0][1]==20);
    c40_release(0x2000);
    assert(c40_capture(vertices,3,state)==2 && !c40_records[1].id[0]);
    assert(c40_records[1].id[1]==c40_records[0].id[1]);
    c40_bind((uintptr_t)ctx,0x2000,0x2080);
    assert(c40_capture(vertices,3,state)==3 && c40_records[2].id[0]!=c40_records[0].id[0]);
    assert(!c40_capture(vertices,2,state));
    mapped=0;assert(!c40_capture(vertices,3,state));
    puts("PASS two bound inputs, UV scale and offset, perspective, release and generation change");
    fill(828,1792);
    mapped=40;state[0x124]=1;state[16]=1;sw[0x90]=3;
    uint8_t surface[208]={0};uint8_t *surf=surface;
    memcpy(sw+0xb0,&surf,8);
    float scale[]={1,1,0,0};memcpy(sw+0x60,scale,16);
    struct c40_vertex quad[4]={{.w=1},{.x=828,.w=1,.uv={1,0}},
      {.x=828,.y=1792,.w=1,.uv={1,1}},{.y=1792,.w=1,.uv={0,1}}};
    uintptr_t pixels=(uintptr_t)top,pitch=3360,capacity=pitch*1792;
    memcpy(surface+0x40,clip+2,8);
    memcpy(state+8,&pixels,8);memcpy(surface+0xa8,&pixels,8);
    memcpy(state+24,&pitch,8);memcpy(surface+0xa0,&pitch,8);
    assert(!c41_begin(state,quad,4));
    assert(c42_bad[6]==1);
    surface[0x64]=8;assert(!c41_begin(state,quad,4) && c42_bad[6]==2);
    surface[0x64]=15;assert(!c41_begin(state,quad,4));
    assert(c42_bad[7]==1);
    mapped=42;unsigned testid=0;
    assert(c42_live(pixels,pitch,&testid)==14 && testid==42);
    assert(!c42_live(pixels,pitch+4,&testid));
    mapped=40;memcpy(surface+0xb8,&capacity,8);
    quad[1].w=2;assert(!c41_begin(state,quad,4));quad[1].w=1;
    for(unsigned y=0;y<1792;y++)memmove(bottom+832*y,bottom+840*y,3312);
    assert(!c72_full && !c72_local);
    unsigned prev72=c23_sent;
    c23_sent=92;
    assert(!c72_allowed(0) && c72_allowed(1));
    assert(!c72_begin(0,828,1791,1));
    c23_sent=96;assert(!c72_allowed(1));
    c23_sent=prev72;
    c72_local=2;c72_local_us=9000;c23_slow=2;c24_touch_until=stamp+10000;
    assert(!c72_allowed(0) && c72_allowed(1));
    c70_owned[0]=c23_src;c70_owned[1]=c23_base;c70_owned[2]=c23_dst;c70_submit=dispatch72;
    assert(c41_begin(state,quad,4));
    assert(c70_attempts==1 && c70_done==1 && !c70_fallback && c72_full==1 && c72_mixed==1);
    c72_local=0;c72_local_us=0;c23_slow=0;c24_touch_until=0;
    uint8_t csd[68]={0};uint8_t *desc=state+8;memcpy(csd,&desc,8);
    unsigned lim[]={(828u<<16)-1,(1792u<<16)-1},uv[]={32768,65536,32768,0};
    memcpy(desc+32,lim,8);memcpy(csd+52,uv,16);
    struct c46_draw draw;
    c46_fn t46[16]={0};uintptr_t ta=(uintptr_t)t46;
    memcpy(state+56,&ta,8);
    assert(c46_prepare(&draw,state,0)==state);
    unsigned offsets46[]={0x459b3b0,0x459b3f0,0x459b438,0x459b498};
    for(unsigned i=0;i<4;i++)t46[i]=(c46_fn)(uintptr_t)offsets46[i];
    assert(c46_prepare(&draw,state,0)==draw.state);
    uint8_t *local=draw.state+8;memcpy(csd,&local,8);
    assert(!draw.plain);
    sw[16]=1;assert(c47_plain_draw(state));state[0x138]=1;assert(!c47_plain_draw(state));
    state[0x138]=0;sw[16]=0;
    uint32_t fast[828];
    assert(c47_copy(desc,csd,0,828,fast) && !memcmp(fast,top,3312));
    assert(!c47_copy(desc,csd,0,828,top+1));
    csd[56]=1;assert(!c47_copy(desc,csd,0,828,fast));csd[56]=0;
    csd[64]=1;assert(!c47_copy(desc,csd,1,828,fast));csd[64]=0;
    assert(c47_sampled && c47_checked<c23_pixels);
    uint32_t backup[828];memcpy(backup,top,3312);memcpy(top,c23_dst,3312);
    for(unsigned i=0;i<4;i++){
        draw.original[i]=test_ref;
        draw.slots[i](csd,828,bottom,i);
        assert(!memcmp(bottom,top,3312));
        top[7]^=1;draw.slots[i](csd,828,bottom,i);top[7]^=1;
        draw.slots[i](csd,827,bottom+1,i);
    }
    assert(c46_pixels==3312 && c46_miss==8);
    memcpy(top,backup,3312);memcpy(bottom,c23_base,3312);memcpy(csd,&desc,8);
    uint32_t saved=top[0];top[0]=c23_dst[0];
    assert(!c44_copy(0,csd,1,bottom));
    assert(!c44_copy(1,csd,1,bottom+1));
    assert(c44_copy(2,csd,1,bottom) && bottom[0]==top[0]);
    top[0]^=1;assert(!c44_copy(2,csd,1,bottom));
    top[0]=saved;bottom[0]=c23_base[0];
    top[17]^=1;assert(!c41_consume(bottom,bottom,top,828));top[17]^=1;
    for(unsigned y=0;y<1792;y++){
        zc_draw6(bottom+y*832,bottom+y*832,top+y*840,828);
        assert(!memcmp(bottom+y*832,expect+y*840,3312));
    }
    c41_finish();
    assert(c72_checked==1 && c72_used==828*1792 && c72_whole==1 && c72_equal==1);
    puts("PASS full panel reserved after local exhaustion, GPU fence and 1483776 verified pixels");
    assert(c41_equal==1 && c41_whole==1 && c41_pixels==828*1792+1+3312 && c44_pixels==1 && !c23_gate);
    assert(!c41_consume(bottom,bottom,top,828));mapped=0;
    puts("PASS live 828x1792 polygon, bounds, perspective, changed foreground and expiry");
    mapped=40;stamp+=50001;
    for(unsigned i=0;i<4;i++){quad[i].x-=7;quad[i].y+=203;}
    int cropped[4]={3,205,810,258};memcpy(state+0x110,cropped,16);
    quad[2].uv[0]=0.5f;assert(!c41_begin(state,quad,4));quad[2].uv[0]=1;
    assert(c41_begin(state,quad,4) && c52_partial && c52_w==807 && c52_h==53);
    assert(!c41_consume(bottom+205*832+2,bottom+205*832+2,top+1690,807));
    for(unsigned y=205;y<258;y++){
        uint32_t *dst=bottom+832*y+3,*fg=top+840*(y-203)+10;
        uint32_t left=dst[-1],right=dst[807];
        for(unsigned x=0;x<807;x++)fast[x]=oracle(fg[x],dst[x]);
        dst[33]^=1;assert(!c41_consume(dst,dst,fg,807));dst[33]^=1;
        assert(c41_consume(dst,dst,fg,807));
        assert(!memcmp(dst,fast,807*4) && left==dst[-1] && right==dst[807]);
    }
    c41_finish();mapped=0;
    assert(c41_equal==2 && c52_complete==2 && c41_whole==1 && c52_area==828*1792+807*53);
    puts("PASS shifted, clipped 807x53 layer, padded pitch, stale background, UV and bounds");
    mapped=40;stamp+=50001;c72_local=0;c72_local_us=0;c41_jobs=0;c41_elapsed=0;
    c40_token=93;c50_current=(struct c50_tag){.desktop=93,.base=(uintptr_t)bottom};
    unsigned unknown=~0u;memcpy(state+16,&unknown,4);
    unsigned size1[]={1,1};memcpy(state+32,size1,8);
    state[0x124]=3;sw[0x90]=0;
    uintptr_t op=0x145b075c;memcpy(state+0x128,&op,8);
    c54_op(state,0x10000000,0x4700000,1);assert(c54_over[0]==1);
    quad[0].x=quad[3].x=2.5f;quad[0].y=quad[1].y=204.5f;
    cropped[0]=0;cropped[1]=0;memcpy(state+0x110,cropped,16);
    assert(c53_open(state,quad,4) && !c53_submit());
    c53_note(bottom+205*832+3,bottom+205*832+3,top,807);
    c53_close();assert(c53_miss==1 && c55_small==1);
    assert(c53_open(state,quad,3) && !c53_submit());
    for(unsigned y=205;y<220;y++){
        uint32_t *d=bottom+y*832+3;
        c53_note(d,d,top,100);c53_note(d+101,d+101,top+101,100);
    }
    c53_close();assert(c55_sparse==1 && !c55_plane.valid);
    assert(c53_open(state,quad,4) && !c53_submit());
    for(int y=257;y>=205;y--){
        uint32_t *d=bottom+y*832+3,*f=top+(y-205)*840;
        c53_note(d+200,d+200,f+200,607);
        c53_note(d,d,f,200);
    }
    c53_close();assert(c53_saved==1 && c55_x==3 && c55_y==205 && c55_plane.w==807 && c55_plane.h==53);
    assert(c53_open(state,quad,4) && c53_submit());
    for(int y=205;y<258;y++){
        uint32_t *d=bottom+y*832+3,*f=top+(y-205)*840;
        c40_token=94;assert(!c41_consume(d,d,f,807));c40_token=93;
        if(y==205)f[12]^=1;
        if(y==206)d[13]^=1;
        if(y==207){d[14]^=1;f[14]^=1;}
        if(y==208){
            uint32_t edge=oracle(f[-1],d[-1]);
            for(unsigned x=0;x<807;x++)fast[x]=oracle(f[x],d[x]);
            zc_draw6(d-1,d-1,f-1,808);assert(!memcmp(fast,d,807*4) && d[-1]==edge);
            continue;
        }
        for(unsigned x=0;x<807;x++)fast[x]=oracle(f[x],d[x]);
        zc_draw6(d,d,f,807);assert(!memcmp(fast,d,807*4));
    }
    c41_finish();c53_close();assert(c53_applied==807*53-42 && c53_saved==2);
    assert(c55_adopt==807*53-42 && c55_kept==2 && c55_y==209 && c55_plane.h==49);
    puts("PASS real write extent, gap rejection, split rows and differing edges");
    assert(c54_partial==4 && c54_used==4*807-42 && c54_cpu==43 && c54_changed==3);
    assert(c54_fg && c54_bg && c54_both);
    puts("PASS foreground only, background only, both changed and fractional edge with full oracle");
    stamp+=250001;assert(c53_open(state,quad,4) && !c53_submit());c53_close();
    c40_token=0;c50_current=(struct c50_tag){0};mapped=0;
    puts("PASS post-sampler multi-slot foreground, missing rows, wrong task, changed pixels and expiry");
    fill(191,2);stamp+=500000;zc_group=2;
    c24_touch_until=stamp-1;
    assert(c49_drain(2,stamp+580000) && !c49_drain(1,stamp+580000));
    for(unsigned j=0;j<128;j++){
        c48_ticket=0;
        if(j&1)assert(!c48_span(top+840,expect,out,191,2));
        else assert(!c48_span(top,bottom,out,191,2));
    }
    assert(pending && !c23_collect());pending(NULL);pending=NULL;assert(c23_collect());
    c50_current=(struct c50_tag){.task=31,.polygon=50,.image=(uintptr_t)bottom,.width=191,.height=2,.pitch=3360};
    c40_task=31;c40_token=71;
    assert(c48_span(top,bottom,out,191,2) && !memcmp(out,expect,191*4));
    top[42]^=1;assert(!c48_span(top,bottom,out,191,2));top[42]^=1;
    assert(!c48_span(top,bottom,bottom+1,191,2));
    assert(c48_span(top,bottom,bottom,191,2) && !memcmp(bottom,expect,191*4));
    assert(c48_alpha==382 && c48_unique==1 && c48_down==2);
    c50_current.task++;c50_current.polygon++;
    assert(c48_span(top+840,bottom,bottom,191,2));
    for(unsigned j=0;j<191;j++)assert(bottom[j]==oracle(top[840+j],expect[j]));
    assert(c49_links==1 && c49_area==191 && c49_pad==65*128);
    assert(c49_first==382 && c49_reuse==191);
    puts("PASS two distinct foregrounds over one live accumulator");
    assert(c51_rows==2 && c51_chain==1 && c51_area==191 && c51_transparent==191);
    c50_current=(struct c50_tag){.task=33,.polygon=52,.base=(uintptr_t)out,.desktop=3,.sid=55,.serial=2};
    bottom[8]^=1;c51_forwarded((uintptr_t)bottom,0,bottom,out,191);assert(!c51_forward);
    bottom[8]^=1;c51_forwarded((uintptr_t)bottom,0,bottom,out,191);
    assert(c51_forward==1 && c51_final==191 && c51_stack==1);
    c50_current=(struct c50_tag){0};c50_attributed=c50_remote=c50_temp=0;
    struct c50_slot *s50=c50_bind((uintptr_t)state,17,91,(struct c50_tag){.base=(uintptr_t)bottom,.sid=4,.serial=5});
    assert(s50 && !c50_bind((uintptr_t)state,18,92,c50_target));
    pthread_t thread;assert(!pthread_create(&thread,NULL,scope_test,state));
    assert(!pthread_join(thread,NULL));
    assert(c50_attributed==2 && c50_remote==2 && c50_direct==1 && c50_pixels==828);
    ZB_SET(s50->state,0);
    assert(!c50_lookup((uintptr_t)state).task);
    puts("PASS cross-thread scope, conflict, row padding and expiry");
    puts("PASS asynchronous transparent spans, stale interior and alias rejection");
    fill(828,1792);
    fault=1;assert""")
render=(fixture.parent.parent/'out/z82-final-parts/manet-z16f-render.inc').read_text()
entry=render[render.index('static void c37_render('):render.index('    if(n==256){ze_draw6')]
wrapper=render[render.index('static void c58_over('):render.index('static void zf_dump(')]
assert 'mask' not in entry and 'c24_pair(' in entry
edit('static unsigned c46_miss;','static unsigned zf_reject[4],fallback27;\n'+entry+'    fallback27++;\n}\n'+wrapper+'static unsigned c46_miss;')
edit("'b.c','-o','test'","'b.c','-lm','-o','test'")
exec(compile(src,str(fixture),'exec'),dict(__file__=str(fixture)))

