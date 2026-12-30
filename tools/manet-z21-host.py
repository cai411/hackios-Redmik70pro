"""Kali host test for the generated z21 direct and shared A2D commands.

Only system waits, cache maintenance, and the hardware are simulated.
The worker, packet builder, display job, row verifier and mailbox come
from the exact generated tree used for the kernel.
"""
from pathlib import Path
import subprocess
import tempfile
import sys,runpy
triple=any(arg in sys.argv for arg in ('--z21a','--z21b'))

here = Path(__file__).resolve().parent
previous = (here / 'manet-z20f-host.py').read_text()
prelude = previous[:previous.index('with tempfile.TemporaryDirectory()')]
scope = {}
exec(prelude.replace('z20f-clean', 'z21a-clean' if triple else 'z21-clean')
     .replace("'/* The optional CA'", "'/* Fixed premultiplied BGRA planes.'"), scope)
part, b, fixture = (scope[name] for name in ('part', 'b', 'code'))
worker = (here / 'manet-z21-worker.inc').read_text().strip()
abi = (here / 'manet-z21-planes.h').read_text().strip()
if triple:
    variant=runpy.run_path(str(here/'manet-z21a-source.py'))
    worker=variant['worker']().strip()
    abi=variant['abi']().strip()
assert b.count(worker) == b.count(abi) == 1
legacy = part(b, 'enum { ZB_N = 256', 'static bool v_job(')
job = part(b, 'static bool d30_job(').replace(
    '__asm__ volatile("dc civac, %0"::"r"(target+y*D30_X+x):"memory");',
    'assert(x<D30_X && y<D30_Y);')
source = fixture.replace('int main(void){', 'static void desktop(void){')
source = source.replace('uint64_t begin,end;} v_slots',
                        'uint64_t begin,end;uint32_t result[21504];} v_slots')
source += r"""
#include <semaphore.h>
#include <pthread.h>
enum { V_W=384, V_H=56, V_WORDS=21504 };
static unsigned v_enabled=1,z16_state=1;
struct b5f_state {unsigned pos,fence;};
static struct b5f_state gpu;
static uint32_t ring[8192],src[49152],out[2][24576];
static volatile uint32_t *dst[2]={out[0],out[1]};
static unsigned head=382;
static bool c33_kick(struct b5f_state*,uint32_t*,unsigned,unsigned,unsigned);
static bool c33_wait(struct b5f_state*,unsigned,unsigned);
static void sim_block(void);
#undef thread_block
#define thread_block(x) sim_block()
#define c30_sync(p,n) assert((p) && (n)>0)
""" + abi + '\n' + worker + '\n' + legacy + '\n' + job + r"""
enum { NOW, QUEUED, RUNNING, GUARD, EXPIRED };
static unsigned mode;
static pthread_t thread;
static sem_t active,release;
static bool result;
static unsigned bank_checks;
static bool damage_target;

/* Check the exact command size and addresses before emulating the pixels. */
static bool c33_kick(struct b5f_state *a,uint32_t *cmd,unsigned from,unsigned pos,unsigned fence){
    assert(from==head && from<7700 && pos+5<=8192 && !a->fence);
    unsigned ix=0,w=256,h=1;
    if(fence>=0x5101){
        assert(fence==0x5100+ca21_job.seq);
        assert(pos-from==72 || pos-from==144);
    }else{
        assert(fence==0x3800+d30.seq && d30.count<=4);
        ix=(d30.seq-1)&1;
        for(unsigned i=0;i<d30.count;i++,from+=72){
            assert(cmd[from+31]==(uint32_t)D30_IOVA(4));
            assert(cmd[from+45]==(uint32_t)D30_IOVA(i));
            assert(cmd[from+14]==(i?U_BLEND:0));
        }
        bank_checks++;
        if(damage_target)d30_dst()[D30_X*D30_Y+4095]^=1;
        assert(pos-from==72);w=384;h=56;
    }
    uint32_t *p=cmd+from;
    assert(p[31]==(ix?0x61168000u:0x610d4000u) && !p[32] && p[34]==w/16);
    assert(p[44]==(w|(h<<15)) && p[45]==0x610a0000u+ix*98304 && !p[46]);
    assert(p[14]==U_BLEND && p[47]==w*32 && !p[49] && !p[51]);
    assert(p[50]==(w-1)*256 && p[52]==(h-1)*256 && !p[54]);
    assert(p[56]==((h-1)<<16)+w-1 && p[70]==p[13] && !p[71]);
    for(unsigned i=0;i<w*h;i++)
        out[ix][i]=u_over(src[ix*24576+i],out[ix][i]);
    if(fence>=0x5101 && pos-from==144){
        for(unsigned k=0;k<72;k++)
            assert(p[k+72]==(k==45?0x610a4000u:p[k]));
        for(unsigned i=0;i<w*h;i++)out[0][i]=u_over(src[4096+i],out[0][i]);
    }
    if(mode==GUARD)out[ix][w*h]^=1;
    a->fence=fence;a->pos=pos+5;
    return true;
}
static bool c33_wait(struct b5f_state *a,unsigned pos,unsigned fence){
    assert(fence==a->fence && pos==a->pos);
    if(mode==RUNNING){
        assert(!sem_post(&active));assert(!sem_wait(&release));
    }
    a->fence=0;
    return mode!=EXPIRED;
}
static void *run_worker(void *arg){
    result=ca21_execute(&gpu,ring,&head,src,dst);
    return NULL;
}
static void sim_block(void){
    if(mode==RUNNING){
        assert(!pthread_create(&thread,NULL,run_worker,NULL));
        assert(!sem_wait(&active));
    }else if(mode!=QUEUED)run_worker(NULL);
}
/* Independent UNORM8 reference. All generated nonempty pixels are mixed. */
static uint32_t expected(uint32_t t,uint32_t b){
    uint32_t v=t;
    for(unsigned s=0;s<32;s+=8)
        v+=((((b>>s)&255)*(255-(t>>24))+127)/255)<<s;
    return v;
}
static void fill(struct ca21_planes *p,unsigned salt){
    for(unsigned i=0;i<256;i++){
        unsigned a=1+(salt*7+i)%254;
        p->top[i]=a<<24|(a/2)<<16|(a/3)<<8|(a/7);
        p->bottom[i]=0xff000000u|((salt*7639+i*1537)&0xffffff);
    }
    assert(ca21_valid(p)==256);
}
static void direct(void){
    struct ca21_live req={.tag=1};
    fill(&req.layers,23);
    assert(!sem_init(&active,0,0) && !sem_init(&release,0,0));
    manet_phase37=1;assert(!manet_ca21_direct(&req));
    manet_phase37=10;assert(!manet_ca21_direct(&req));
    manet_phase37=2;
    req.tag=0;assert(!manet_ca21_direct(&req));
    req.tag=97;assert(!manet_ca21_direct(&req));req.tag=1;
    req.seq=1;assert(!manet_ca21_direct(&req));req.seq=0;
    req.layers.top[0]=1;assert(!manet_ca21_direct(&req));fill(&req.layers,23);
    req.layers.bottom[255]=0x01010201;assert(!manet_ca21_direct(&req));fill(&req.layers,23);
    assert(!ca21_serial);
    mode=QUEUED;assert(!manet_ca21_direct(&req) && !ca21_state);
    assert(ca21_timeouts==1 && ca21_serial==1 && !req.fence && head==382);
    mode=RUNNING;assert(!manet_ca21_direct(&req));
    assert(ca21_state==5 && ca21_timeouts==2 && !req.fence);
    assert(!manet_ca21_direct(&req) && ca21_serial==2);
    assert(!sem_post(&release) && !pthread_join(thread,NULL));
    assert(result && !ca21_state && !req.fence && head==459);
    mode=NOW;manet_phase37=9;
    for(unsigned i=3;i<=96;i++){
        req=(struct ca21_live){.tag=i};fill(&req.layers,i);
        assert(manet_ca21_direct(&req) && result && !ca21_state);
        assert(req.seq==i && req.fence==0x5100+i && req.phase==9 && req.tag==i);
        for(unsigned j=0;j<256;j++)
            assert(req.output[j]==expected(req.layers.top[j],req.layers.bottom[j]));
    }
    req=(struct ca21_live){.tag=1};fill(&req.layers,2);
    assert(!manet_ca21_direct(&req) && ca21_serial==96 && !ca21_state);
    assert(ca21_direct_mixed==95*256 && ca21_served==95);
    assert(!sem_destroy(&active) && !sem_destroy(&release));
    puts("PASS direct BGRA bytes, invalid input, phases, queued cancellation, busy timeout, delayed retirement, 96-request limit");
}
static void bank(unsigned tag,unsigned seq,unsigned frame,unsigned sid,bool audit){
    static struct ca21_planes want[78];
    struct ca21_out resp;
    struct ca21_pack p={.tag=tag};
    assert(!manet_ca21_output(&resp));
    for(unsigned i=0;i<26;i++){
        p.index=i;
        for(unsigned j=0;j<3;j++){
            fill(&want[3*i+j],tag*79+3*i+j);
            p.planes[j]=want[3*i+j];
        }
        if(!i){
            p.index=1;assert(!manet_ca21_input(&p));p.index=0;
            p.tag=257;assert(!manet_ca21_input(&p));p.tag=tag;
            p.planes[2].bottom[37]=1;assert(!manet_ca21_input(&p));p.planes[2]=want[2];
        }
        assert(manet_ca21_input(&p));assert(!manet_ca21_input(&p));
        assert(!manet_ca21_output(&resp));
        if(i!=25)assert(!ca21_stage(NULL,NULL));
        memset(p.planes,0,sizeof(p.planes));
    }
    assert(ca21_bank==2);
    if(audit){
        struct zd_batch q={.first=811,.last=817,.tag=1,.count=2};
        for(unsigned n=0;n<2;n++){
            struct zb_row *r=&q.rows[n];r->tag=1;r->width=256;
            for(unsigned j=0;j<256;j++){
                r->top[j]=0x80112233u;r->bottom[j]=0xffee0000u+n*256+j;
                r->ref[j]=expected(r->top[j],r->bottom[j]);
            }
        }
        assert(manet_zb_send(&q));
    }
    unsigned ix=(seq-1)&1;
    v_slots[ix]=(struct v_slot){.frame=frame,.sid=sid,.done=seq-2,.full=1,.begin=frame*10,.end=frame*10+8};
    d30_stage(layers,4,frame);d30.seq=seq;
    unsigned prev=head;
    if(damage_target || mode==EXPIRED){
        assert(!d30_job(&gpu,ring,&head,src,dst,seq));
        assert(!manet_ca21_output(&resp) && !v_slots[ix].ok && v_slots[ix].done!=seq);
        return;
    }
    assert(d30_job(&gpu,ring,&head,src,dst,seq));
    assert(head==prev+365 && d30.commands==5 && v_slots[ix].done==seq && v_slots[ix].ok);
    assert(ca21_bank==4);
    for(unsigned i=0;i<13;i++){
        assert(!manet_ca21_input(&p));
        assert(manet_ca21_output(&resp));
        assert(resp.seq==seq && resp.fence==0x3800+seq && resp.frame==frame && resp.sid==sid);
        assert(resp.index==i && resp.tag==tag);
        for(unsigned j=0;j<6;j++)for(unsigned k=0;k<256;k++){
            struct ca21_planes *q=&want[i*6+j];
            assert(resp.output[j][k]==expected(q->top[k],q->bottom[k]));
        }
    }
    assert(!manet_ca21_output(&resp) && !ca21_bank);
    struct zd_reply old;
    if(audit){
        assert(manet_zb_recv(&old) && !old.mismatch && old.job.count==2);
        assert(old.job.seq==seq && old.job.frame==frame && old.job.sid==sid && zb_exact==2);
    }
    assert(!manet_zb_recv(&old));
    for(unsigned i=0;i<56;i++)for(unsigned j=368;j<384;j++){
        unsigned q=i*16+j-368;
        uint32_t target=(audit && q<512)?expected(0x80112233u,0xffee0000u+q):0;
        assert(out[ix][i*384+j]==target);
    }
}
static void batches(bool inject){
    head=382;
    assert(d30_map());d30_available=true;
    layers[0]=(struct d30_input){{828,1792,0,0,1440,3200},(const uint8_t*)input,3360,4};
    for(unsigned i=1;i<4;i++)
        layers[i]=(struct d30_input){{75,35,i*18,i*20,340,366},(uint8_t*)overlay,320,5+i};
    bank(1,2,81,15,!inject);
    if(inject){
        assert(!ca21_done && ca21_work==1 && ca21_bank==3);
    }else{
        bank(2,3,82,19,false);
        assert(ca21_done==2 && ca21_work==2 && bank_checks==2 && ca21_mixed==2*78*256);
    }
    d30_unmap();free((void*)memory);
    if(inject){puts("PASS failed display job withholds batch output");return;}
    puts("PASS 2 x 78 paired rows, four display layers plus one atlas, 39936 exact pixels, 2 old audit rows, both slots, tags, fences, frames, SIDs");
}
int main(int argc,char **argv){
    if(argc==1){desktop();return 0;}
    if(argv[1][0]=='c'){direct();batches(false);return 0;}
    if(argv[1][0]=='b'){
        damage_target=argv[1][1]=='g';
        mode=damage_target?NOW:EXPIRED;
        batches(true);return 0;
    }
    mode=argv[1][0]=='g'?GUARD:EXPIRED;
    struct ca21_live req={.tag=1};fill(&req.layers,17);
    assert(!manet_ca21_direct(&req) && !result && !req.fence && !ca21_served);
    puts(mode==GUARD?"PASS guard corruption rejected":"PASS missing fence rejected");
}
"""
with tempfile.TemporaryDirectory() as work:
    exe = Path(work) / 'test'
    subprocess.run(['gcc', '-std=c11', '-O2', '-pthread', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', '-x', 'c', '-o', exe, '-'],
                   input=source, text=True, check=True)
    for args in (['combined'], ['guard'], ['expired'], ['bguard'], ['bexpired'], []):
        subprocess.run([exe, *args], check=True, timeout=120)
