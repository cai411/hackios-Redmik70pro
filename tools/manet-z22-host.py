"""Run generated z22 mapping, projection mailbox and z20f display tests on a fake A2D."""
from pathlib import Path
import subprocess
import tempfile

# Reuse the exact z20f fixture, including the original four-layer regression.
host = Path(__file__).with_name('manet-z20f-host.py').read_text()
source = host[:host.index('with tempfile.TemporaryDirectory()')]
assert source.count('var53c37z20f-clean') == 1
scope = {}
exec(source.replace('var53c37z20f-clean', 'var53c37z22-clean'), scope)
code = scope['code']
for name in ('manet-z22-abi.h','manet-z22-worker.inc'):
    piece=Path(__file__).with_name(name).read_text().strip()
    assert piece in scope['b'], f"regenerate stale z22 tree at {scope['root']}: {name}"
    assert piece in code, 'missing in host extraction: '+name
assert 'if(!ca22_execute(a,ring,head))' in scope['b']

def replace(old, new):
    global code
    assert code.count(old)==1, old
    code=code.replace(old,new)

replace('#define thread_block(x) ((void)0)', r"""
#include <pthread.h>
struct b5f_state { unsigned unused; };
static unsigned manet_z16_window=1;
static bool c33_kick(struct b5f_state *,uint32_t *,unsigned,unsigned,unsigned);
static bool c33_wait(struct b5f_state *,unsigned,unsigned);
static void c30_sync(volatile uint32_t *,unsigned);
static int copyin(uint64_t,void *,size_t);
static int copyout(const void *,uint64_t,size_t);
static void wait_for_worker(void);
#define thread_block(x) wait_for_worker()
#define hakios_say printf
""")

# Include every page of both new mappings in the original PTE sweep. Derive
# the expected PA and permissions independently, including the unmapped gaps.
replace('    uint64_t *t=(uint64_t*)memory;\n    for(unsigned j=0;j<16384;j++){', r"""
    assert(CA22_SRC==5 && CA22_DST==6);
    assert(D30_IOVA(5)==0x103400000ULL && D30_IOVA(6)==0x103a00000ULL);
    assert(d30_src(5)==d30_dst()+D30_X*D30_Y+4096);
    assert(d30_src(6)==d30_src(5)+CA22_PIXELS);
    assert((uintptr_t)(d30_src(6)+CA22_PIXELS+4096)<=memory+D30_ALLOC_BYTES);
    uint64_t *t=(uint64_t*)memory;
    unsigned mapped=0;
    for(unsigned j=0;j<16384;j++){
        uint64_t addr=0x100000000ULL+4096ULL*j;
        uint64_t expect=0;
        for(unsigned i=0;i<=6;i++){
            unsigned size=(i==4?D30_OUT_BYTES:D30_LAYER_BYTES);
            bool writable=i==4 || i==6;
            if(writable)size+=16384;
            uint64_t offset=addr-D30_IOVA(i);
            if(offset<size){
                assert(!expect);
                expect=kvtophys((uintptr_t)d30_src(i)+offset)|(writable?0xe43u:0xec3u)|(3ULL<<53);
                assert(t[j/512]==(kvtophys(memory+(1+j/512)*4096)|3));
                mapped++;
            }
        }
        assert(t[512+j]==expect);
    }
    assert(mapped==(6*D30_LAYER_BYTES+D30_OUT_BYTES+32768)/4096);
    test_mailbox();
    for(unsigned j=0;j<8196+D30_OUT_BYTES/4096+4;j++){
""")
replace('int main(void){',r"""
static struct b5f_state gpu;
static uint32_t ring[8192],src22[CA22_PIXELS+1],out22[CA22_PIXELS+1];
static unsigned head=17,in_copies,out_copies,kicks,waits,active;
static struct ca22_req reference;
enum fault {NONE,INPUT,OUTPUT,QUEUED,LATE,BAD_FENCE,GUARD,KICK,WAIT,BAD_HEAD};
static enum fault fault;
static pthread_t worker;
static pthread_barrier_t gate;
static void rendezvous(void){
    int rc=pthread_barrier_wait(&gate);
    assert(!rc || rc==PTHREAD_BARRIER_SERIAL_THREAD);
}
static int copyin(uint64_t a,void *dst,size_t size){
    assert(ca22_state==1 && a==(uintptr_t)src22 && dst==d30_src(5));
    assert(size==4*reference.pitch*reference.height);
    in_copies++;
    if(fault==INPUT)return 1;
    memcpy(dst,(void *)(uintptr_t)a,size);
    return 0;
}
static int copyout(const void *src,uint64_t b,size_t size){
    assert(ca22_state==1 && b==(uintptr_t)out22 && src==d30_src(6));
    assert(size==4*reference.rows*CA22_PITCH);
    out_copies++;
    if(fault==OUTPUT)return 1;
    memcpy((void *)(uintptr_t)b,src,size);
    return 0;
}
static void c30_sync(volatile uint32_t *buf,unsigned words){
    assert((buf==d30_src(5) && words==reference.pitch*reference.height) ||
           (buf==d30_src(6) && (words==reference.rows*CA22_PITCH+4096 || words==reference.rows*CA22_PITCH)) ||
           (buf==d30_src(6)+reference.rows*CA22_PITCH && words==4096));
}
/* Decode the submitted Q8 crop from the packet. Simulate bilinear filtering
 * in Q16. This checks addressing, pitch, transfer and fencing, not real GPU
 * filter precision or throughput. */
static unsigned coord(unsigned i,unsigned length,unsigned a,unsigned b,unsigned limit){
    uint64_t q=(a<<8)+((uint64_t)(2*i+1)*(b-a+256)*128)/length;
    if(q<32768)return 0;
    q-=32768;
    return q>((limit-1)<<16)?(limit-1)<<16:(unsigned)q;
}
static uint32_t sample22(uint32_t *base,unsigned pitch,unsigned width,unsigned height,unsigned u,unsigned v){
    unsigned x=u>>16,y=v>>16;
    assert(x<width && y<height);
    unsigned dx=x+1<width,dy=(y+1<height)*pitch;
    uint32_t *p=base+y*pitch+x;
    uint64_t fx=u&65535,fy=v&65535;
    uint32_t result=0;
    for(unsigned s=0;s<32;s+=8){
        uint64_t a=((p[0]>>s)&255)*(65536-fx)+((p[dx]>>s)&255)*fx;
        uint64_t b=((p[dy]>>s)&255)*(65536-fx)+((p[dy+dx]>>s)&255)*fx;
        result|=(uint32_t)((a*(65536-fy)+b*fy+(1ULL<<31))>>32)<<s;
    }
    return result;
}
static bool c33_kick(struct b5f_state *a,uint32_t *cmd,unsigned from,unsigned pos,unsigned seq){
    assert(a==&gpu && cmd==ring && from==head && pos==from+72 && pos+5<=8192);
    assert(ca22_state==3 && !ca22_job.input && !ca22_job.output);
    assert(seq==0x5300+ca22_submitted && ca22_job.tag==reference.tag);
    kicks++;
    if(fault==KICK)return false;
    uint32_t *p=cmd+from;
    assert(!p[14] && p[70]==p[13] && !p[71]);
    assert((((uint64_t)p[32]<<32)|p[31])==D30_IOVA(6) && p[34]*16==CA22_PITCH);
    assert((((uint64_t)p[46]<<32)|p[45])==D30_IOVA(5) && p[47]==reference.pitch*32);
    unsigned w=p[44]&32767,h=p[44]>>15,pitch=p[47]>>5;
    unsigned rows=1+(p[56]>>16),width=1+(p[56]&65535);
    assert(w==reference.width && h==reference.height && !p[54] && rows==reference.rows && width==828);
    assert(p[49]==reference.x0 && p[50]==reference.x1 && p[51]==reference.y0 && p[52]==reference.y1);
    assert(!memcmp(d30_src(5),src22,pitch*h*4));
    for(unsigned y=0;y<rows;y++){
        unsigned v=coord(y,rows,p[51],p[52],h);
        for(unsigned x=0;x<CA22_PITCH;x++){
            unsigned u=coord(x,width,p[49],p[50],w);
            uint32_t *out=d30_src(6)+y*CA22_PITCH+x;
            assert(*out==0);
            *out=x<width?sample22(d30_src(5),pitch,w,h,u,v):0xbadc0deu;
        }
    }
    if(fault==GUARD)d30_src(6)[rows*CA22_PITCH+4095]^=1;
    return true;
}
static bool c33_wait(struct b5f_state *a,unsigned pos,unsigned seq){
    assert(a==&gpu && pos==head+77 && seq==0x5300+ca22_submitted);
    waits++;
    if(fault==LATE){rendezvous();rendezvous();}
    return fault!=WAIT;
}
static void *retire(void *arg){
    assert(ca22_execute(&gpu,ring,&head));
    return NULL;
}
static void wait_for_worker(void){
    if(!active)return; /* original z20f display-only timeout tests */
    assert(ca22_state==2);
    if(fault==QUEUED)return;
    if(fault==LATE){
        assert(!pthread_create(&worker,NULL,retire,NULL));
        rendezvous();
        return;
    }
    bool ok=ca22_execute(&gpu,ring,&head);
    assert(ok==(fault!=GUARD && fault!=KICK && fault!=WAIT && fault!=BAD_HEAD));
    if(fault==BAD_FENCE)ca22_job.fence^=1;
}
static struct ca22_req make_req(unsigned w,unsigned h,unsigned n){
    return (struct ca22_req){.input=(uintptr_t)src22,.output=(uintptr_t)out22,.tag=1,
        .width=w,.height=h,.pitch=(w+15)&~15u,.rows=n,.x1=(w-1)*256,.y1=(h-1)*256};
}
static void reject(struct ca22_req bad){
    unsigned prior=in_copies;
    assert(!manet_ca22_submit(&bad) && !ca22_state && prior==in_copies);
}
static void invalid(void){
    struct ca22_req good=make_req(828,1792,1792);
    assert(ca22_valid(&good) && !manet_ca22_submit(NULL));
#define BAD(field,value) do {struct ca22_req r=good;r.field=value;reject(r);}while(0)
    BAD(input,0);BAD(output,0);BAD(input,1);BAD(output,3);
    BAD(input,UINT64_MAX-3);BAD(output,UINT64_MAX-3);
    BAD(input,good.output+4);BAD(output,good.input+4);
    BAD(tag,0);BAD(tag,97);BAD(seq,1);BAD(fence,1);
    BAD(width,0);BAD(width,4097);BAD(height,0);BAD(height,4097);BAD(height,1793);
    BAD(pitch,828);BAD(pitch,UINT32_MAX);BAD(rows,0);BAD(rows,1793);
    BAD(x0,good.x1+1);BAD(y0,good.y1+1);BAD(x1,good.x1+1);BAD(y1,UINT32_MAX);
#undef BAD
    manet_phase37=1;reject(good);manet_phase37=10;reject(good);manet_phase37=8;
    d30_available=false;reject(good);d30_available=true;
    assert(!kicks && !in_copies && !out_copies && !ca22_submitted);
}
static int send(struct ca22_req r,enum fault f){
    fault=f;
    unsigned before=out_copies,prior=head,done=ca22_done,pixels=ca22_pixels;
    reference=r;
    unsigned count=r.rows*CA22_PITCH;
    memset(out22,0x33,(count+1)*4);
    active=1;
    int ok=manet_ca22_submit(&r);
    active=0;
    assert(out22[count]==0x33333333);
    if(!ok){
        assert(f!=NONE && !r.seq && !r.fence);
        assert(out_copies==before+(f==OUTPUT));
        for(unsigned i=0;i<count;i++)assert(out22[i]==0x33333333);
        return 0;
    }
    assert(f==NONE && !ca22_state && r.seq==ca22_submitted && r.fence==0x5300+r.seq);
    assert(out_copies==before+1 && head==prior+77 && ca22_done==done+1 && ca22_pixels==pixels+828*r.rows);
    for(unsigned y=0;y<r.rows;y++)for(unsigned x=0;x<CA22_PITCH;x++){
        uint32_t value=out22[CA22_PITCH*y+x];
        if(x>=828)assert(!value);
        else if(!r.x0 && !r.y0){
            unsigned u=u_axis(x,r.width,828),v=u_axis(y,r.height,r.rows);
            assert(value==sample22(src22,r.pitch,r.width,r.height,u,v));
        }else assert(value==d30_src(6)[CA22_PITCH*y+x]);
    }
    return 1;
}
static enum fault fatal_case;
static void test_mailbox(void){
    for(unsigned i=0;i<CA22_PIXELS;i++)src22[i]=0xf2010307u*i+7;
    uint32_t *panel_guard=d30_dst()+D30_X*D30_Y;
    struct ca22_req small=make_req(17,9,13);
    if(fatal_case){
        if(fatal_case==BAD_HEAD)head=7700;
        assert(!send(small,fatal_case));
        assert(ca22_state==5 && ca22_timeout==1 && !ca22_done && !ca22_pixels);
        assert(!manet_ca22_submit(&small) && !out_copies && in_copies==1);
        d30_unmap();free((void*)memory);
        printf("PASS worker failure %u keeps mailbox quarantined\n",fatal_case);
        exit(0);
    }
    invalid();
    assert(!send(small,INPUT) && !ca22_state && !ca22_submitted);
    manet_z16_window=0;assert(!send(small,QUEUED) && !ca22_state && !ca22_submitted);
    manet_z16_window=1;
    assert(!send(small,QUEUED) && !ca22_state && !kicks && ca22_timeout==1);
    assert(ca22_execute(&gpu,ring,&head) && !kicks);
    assert(!pthread_barrier_init(&gate,NULL,2));
    assert(!send(small,LATE) && ca22_state==5 && ca22_timeout==2 && !ca22_done);
    assert(!manet_ca22_submit(&small) && !out_copies);
    rendezvous();
    assert(!pthread_join(worker,NULL));
    assert(!pthread_barrier_destroy(&gate));
    assert(!ca22_state && ca22_done==1 && !out_copies);
    assert(!send(small,OUTPUT) && !ca22_state);
    assert(!send(small,BAD_FENCE) && !ca22_state);
    assert(send(make_req(828,1792,1792),NONE));
    assert(send(make_req(414,896,1792),NONE));
    assert(send(make_req(4096,13,3),NONE));
    small.x0=39;small.x1-=82;small.y0=129;small.y1-=47;
    assert(send(small,NONE));
    small=make_req(1,1,1);
    while(ca22_submitted<CA22_LIMIT)assert(send(small,NONE));
    reject(small);
    assert(kicks==waits && ca22_done==CA22_LIMIT-1 && !ca22_state);
    for(unsigned i=0;i<4096;i++)assert(panel_guard[i]==0x306ead00u+i);
    manet_ca22_dump();
    puts("PASS private projections, full-size, fractional crop, pitch, validation, IO faults, timeouts, fence, budget");
}
int main(int argc,char **argv){
    if(argc>1)fatal_case=(enum fault)atoi(argv[1]);
""")
with tempfile.TemporaryDirectory() as directory:
    exe=Path(directory)/'test'
    subprocess.run(['gcc','-std=c11','-D_XOPEN_SOURCE=700','-pthread','-O2','-g','-no-pie',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all','-x','c','-o',exe,'-'],
                   input=code,text=True,check=True)
    for case in (6,7,8,9):
        subprocess.run([exe,str(case)],check=True)
    subprocess.run([exe],check=True)
