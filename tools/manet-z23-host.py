"""Exercise the generated full-surface mailbox and both packet formats.

Runs in Kali. This is an A2D packet decoder and CPU model, not a device test.
"""
from pathlib import Path
import subprocess
import tempfile

if not __debug__:
    raise RuntimeError("Host regression requires assertions")
tools=Path(__file__).resolve().parent
fixture=tools/'manet-z22-host.py'
source=fixture.read_text().split('with tempfile.TemporaryDirectory() as directory:')[0]
assert source.count('var53c37z22-clean')==1
source=source.replace('var53c37z22-clean','var53c37z23-clean')
source=source.replace("'manet-z22-worker.inc'","'manet-z23-abi.h','manet-z23-worker.inc'")
env=dict(__file__=str(fixture))
exec(compile(source,str(fixture),'exec'),env)
code=env['code']
board=env['scope']['root']
driver=(board/'input.c').read_text()
assert (tools/'manet-z23-abi.h').read_text().strip() in driver
assert """if(cmd==_IOWR('H',51,struct ca23_req)){
        if(!manet_z16_reader() || __atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1)
            return EPERM;
        struct ca23_req *q=(struct ca23_req *)data;
        if(!ca23_valid(q))return EINVAL;
        return manet_ca23_submit(q)?0:EBUSY;
    }""" in driver

def replace(old,new):
    global code
    if code.count(old)!=1:raise RuntimeError('unexpected fixture: '+old[:80])
    code=code.replace(old,new)

replace('enum fault {NONE,INPUT,OUTPUT,QUEUED,LATE,BAD_FENCE,GUARD,KICK,WAIT,BAD_HEAD};',
        '''enum fault {NONE,INPUT,OUTPUT,QUEUED,LATE,BAD_FENCE,GUARD,KICK,WAIT,BAD_HEAD,BACK};
static uint32_t back23[CA22_PIXELS+1];
static unsigned over23,back_copies;
static unsigned target_pitch(void){return over23?reference.pitch:CA22_PITCH;}''')
replace('    assert(ca22_state==1 && a==(uintptr_t)src22 && dst==d30_src(5));',
        '''    if(over23 && a==(uintptr_t)back23){
        assert(ca22_state==1 && dst==d30_src(6));
        assert(size==4*reference.height*reference.pitch);
        ++back_copies;
        if(fault==BACK)return 1;
        memcpy(dst,back23,size);return 0;
    }
    assert(ca22_state==1 && a==(uintptr_t)src22 && dst==d30_src(5));''')
assert code.count('reference.rows*CA22_PITCH')==4
code=code.replace('reference.rows*CA22_PITCH','reference.rows*target_pitch()')
assert code.count('seq==0x5300+ca22_submitted')==2
code=code.replace('seq==0x5300+ca22_submitted','seq==0x5300+ca22_submitted+ca23_submitted')
replace('r.seq==ca22_submitted &&','r.seq==ca22_submitted+ca23_submitted &&')
replace('    assert(!p[14] && p[70]==p[13] && !p[71]);',r'''
    if(over23){
        unsigned w=p[44]&32767,h=p[44]>>15,rows=(p[56]>>16)+1;
        unsigned src_pitch=p[47]>>5,dst_pitch=16*p[34];
        assert(ca23_over && p[14]==0x3809c041u && p[70]==p[13] && !p[71]);
        assert((((uint64_t)p[32]<<32)|p[31])==D30_IOVA(6));
        assert((((uint64_t)p[46]<<32)|p[45])==D30_IOVA(5));
        assert(!(p[47]&31) && src_pitch==dst_pitch && dst_pitch==reference.pitch);
        assert(w==reference.width && h==reference.height && rows==h);
        assert(!p[54] && 1+(p[56]&65535)==w);
        assert(!p[49] && !p[51] && p[50]==(w-1)*256 && p[52]==(h-1)*256);
        uint32_t *src=d30_src(5),*dst=d30_src(6);
        assert(!memcmp(src,src22,4*h*src_pitch));
        assert(!memcmp(dst,back23,4*h*dst_pitch));
        for(unsigned y=0;y<h;y++)for(unsigned x=0;x<dst_pitch;x++){
            unsigned k=y*dst_pitch+x;
            dst[k]=x<w?u_over(src[k],dst[k]):0xbadc0deu;
        }
        if(fault==GUARD)dst[h*dst_pitch+4095]^=1;
        return true;
    }
    assert(!ca23_over && !p[14] && p[70]==p[13] && !p[71]);
''')
replace('static enum fault fatal_case;',r'''
static enum fault fatal_case;
static struct ca23_req pair23(unsigned w,unsigned h){
    return (struct ca23_req){.front=(uintptr_t)src22,.back=(uintptr_t)back23,
        .output=(uintptr_t)out22,.width=w,.height=h,.pitch=(w+15)&~15u,.tag=11};
}
static void reject23(struct ca23_req q){
    unsigned reads=in_copies+back_copies, writes=out_copies, state=ca22_state;
    assert(!manet_ca23_submit(&q) && reads==in_copies+back_copies &&
           writes==out_copies && state==ca22_state);
}
static void invalid23(void){
    struct ca23_req good=pair23(828,1792);
    assert(ca23_valid(&good) && !ca23_valid(NULL) && !manet_ca23_submit(NULL));
#define INVALID23(field,value) do {struct ca23_req q=good;q.field=value;reject23(q);}while(0)
    INVALID23(front,0);INVALID23(back,0);INVALID23(output,0);
    INVALID23(front,1);INVALID23(back,2);INVALID23(output,3);
    INVALID23(front,UINT64_MAX-3);INVALID23(back,UINT64_MAX-3);INVALID23(output,UINT64_MAX-3);
    INVALID23(front,good.back);INVALID23(front,good.output+4);
    INVALID23(back,good.front+4);INVALID23(back,good.output-4);
    INVALID23(output,good.front);INVALID23(output,good.back-4);
    INVALID23(height,0);INVALID23(height,1793);INVALID23(width,0);INVALID23(width,829);
    INVALID23(pitch,828);INVALID23(pitch,UINT32_MAX);
    INVALID23(tag,0);INVALID23(tag,97);INVALID23(fence,1);INVALID23(seq,1);
#undef INVALID23
    manet_phase37=1;reject23(good);manet_phase37=10;reject23(good);manet_phase37=8;
    d30_available=false;reject23(good);d30_available=true;
}
/* Independent integer oracle for already-premultiplied bytes. */
static uint32_t oracle23(uint32_t top,uint32_t bottom){
    uint32_t out=0;
    for(unsigned s=0;s<32;s+=8){
        unsigned a=(top>>s)&255,b=(bottom>>s)&255;
        unsigned t=b*(255-(top>>24))+128;
        unsigned x=a+((t+(t>>8))>>8);
        out|=(x>255?255u:x)<<s;
    }
    return out;
}
static int send23(struct ca23_req q,enum fault f){
    fault=f;
    unsigned count=q.pitch*q.height,prior=head,done=ca23_done,pixels=ca23_pixels;
    unsigned old22=ca22_submitted,submitted=ca23_submitted;
    unsigned reads=in_copies,writes=out_copies,bg=back_copies;
    reference=make_req(q.width,q.height,q.height);reference.tag=q.tag;
    memset(out22,0x4d,(count+1)*4);
    src22[count]=0xabcdef01u;back23[count]=0xef013579u;
    active=1;over23=1;
    int ok=manet_ca23_submit(&q);
    active=0;
    assert(out22[count]==0x4d4d4d4d && src22[count]==0xabcdef01u && back23[count]==0xef013579u);
    assert(old22==ca22_submitted && in_copies==reads+1 && back_copies==bg+(f!=INPUT));
    if(!ok){
        assert(f!=NONE && !q.seq && !q.fence && out_copies==writes+(f==OUTPUT));
        for(unsigned i=0;i<count;i++)assert(out22[i]==0x4d4d4d4d);
        return 0;
    }
    assert(f==NONE && !ca22_state && q.seq==ca22_submitted+ca23_submitted && q.fence==0x5300+q.seq);
    assert(out_copies==writes+1 && head==prior+77 && ca23_submitted==submitted+1 &&
           ca23_done==done+1 && ca23_pixels==pixels+q.width*q.height);
    for(unsigned i=0;i<count;i++){
        uint32_t expected=i%q.pitch<q.width?oracle23(src22[i],back23[i]):0;
        assert(out22[i]==expected);
    }
    return 1;
}
static void test_over23(void){
    uint32_t *panel_guard=d30_dst()+D30_X*D30_Y;
    struct ca23_req small=pair23(37,21);
    struct ca22_req crop=make_req(13,5,11);
    if(fatal_case){
        if(fatal_case==BAD_HEAD)head=7700;
        assert(!send23(small,fatal_case) && ca22_state==5 && ca23_timeout==1);
        reject23(small);
        assert(!manet_ca22_submit(&crop) && !out_copies && !ca23_done && !ca23_pixels);
        d30_unmap();free((void*)memory);
        printf("PASS CA23 failure %u closes both paths\n",fatal_case);
        return;
    }
    invalid23();
    assert(!send23(small,INPUT) && !ca22_state && !ca23_submitted);
    assert(!send23(small,BACK) && !ca22_state && !ca23_submitted);
    manet_z16_window=0;assert(!send23(small,QUEUED) && !ca22_state && !ca23_submitted);
    manet_z16_window=1;
    assert(!send23(small,QUEUED) && !ca22_state && !kicks && ca23_timeout==1);
    assert(ca22_execute(&gpu,ring,&head) && !kicks);
    assert(!pthread_barrier_init(&gate,NULL,2));
    assert(!send23(small,LATE) && ca22_state==5 && ca23_timeout==2 && !ca23_done);
    reject23(small);
    assert(!manet_ca22_submit(&crop) && !out_copies);
    rendezvous();assert(!pthread_join(worker,NULL));assert(!pthread_barrier_destroy(&gate));
    assert(!ca22_state && ca23_done==1 && !out_copies);
    assert(!send23(small,OUTPUT) && !ca22_state);
    assert(!send23(small,BAD_FENCE) && !ca22_state);
    for(unsigned i=0;i<CA22_PIXELS;i++){
        src22[i]=u_opacity(0xff000000u|((i*7711u)&0xffffff),i&255);
        back23[i]=u_opacity(0xff000000u|((i*551u+71)&0xffffff),(i/256)&255);
    }
    assert(send23(pair23(828,1792),NONE));
    assert(send23(pair23(373,807),NONE));
    assert(send23(pair23(1,1792),NONE));
    assert(send23(pair23(16,1),NONE));
    assert(send23(pair23(1,1),NONE));
    while(ca22_submitted+ca23_submitted<CA23_LIMIT){
        if((ca22_submitted+ca23_submitted)&1){over23=0;assert(send(crop,NONE));}
        else assert(send23(small,NONE));
    }
    reject23(small);reject(crop);
    assert(ca22_done==ca22_submitted && ca23_done==ca23_submitted-1 &&
           ca23_timeout==2 && !ca22_timeout && kicks==waits);
    for(unsigned i=0;i<4096;i++)assert(panel_guard[i]==0x306ead00u+i);
    manet_ca22_dump();
    d30_unmap();free((void*)memory);
    puts("PASS CA23 full 828x1792 and 373x807, all alpha pairs, padding, guards, faults, timeout, cross-path budget");
}
''')
replace('    if(argc>1)fatal_case=(enum fault)atoi(argv[1]);',r'''
    if(argc>1)fatal_case=(enum fault)atoi(argv[1]);
    if(argc==3){assert(d30_map());d30_available=true;test_over23();return 0;}
''')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory:
        exe=Path(directory)/'test'
        subprocess.run(['gcc','-std=c11','-D_XOPEN_SOURCE=700','-pthread','-O2','-g','-no-pie',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all','-x','c','-o',exe,'-'],
                       input=code,text=True,check=True)
        for suffix in ([],['ca23']):
            for case in (6,7,8,9,0):
                subprocess.run([exe,str(case),*suffix],check=True,timeout=120)
