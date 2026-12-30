"""Kali offline loopback for the staged client's real call site and kernel dispatcher.
No phone transport or real ioctl. Exercise the same image components as z21.
"""
from pathlib import Path
import subprocess,tempfile,sys,runpy
profile='--z21b' in sys.argv
triple=profile or '--z21a' in sys.argv

tools=Path(__file__).resolve().parent
variant='z21b' if profile else 'z21a' if triple else 'z21'
stage=tools.parent/'out'/(variant+'-parts')
prev=tools/'manet-z21-host.py'
ctx={'__file__':str(prev)}
driver=prev.read_text()
exec(compile(driver[:driver.index('with tempfile.TemporaryDirectory() as work:')],str(prev),'exec'),ctx)
kernel=ctx['source'].split('int main(int argc,char **argv)')[0]
# Substitute the production queue entry and replace the old host transmit
# stub by the generated d30_job. Decode display and atlas commands together.
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
start=kernel.index('static unsigned manet_v_begin(')
end=kernel.index('static void manet_z16_publish(unsigned);',start)
v=ctx['part'](ctx['b'],'unsigned manet_v_begin(unsigned frame,')
kernel=kernel[:start]+'unsigned manet_z4a_prime;\n'+v+kernel[end:]
kernel=once(kernel,'uint32_t result[21504];','struct { unsigned n; } atlas;uint32_t result[21504];')
start=kernel.index('static void manet_z16_publish(unsigned seq){')
end=kernel.index('static struct d30_input layers[4];',start)
kernel=kernel[:start]+'static void simulate_draw(uint32_t *,unsigned);\n'+kernel[end:]
kernel=once(kernel,'assert(cmd[from+14]==(i?U_BLEND:0));',
            'assert(cmd[from+14]==(i?U_BLEND:0));simulate_draw(cmd+from,i);')
kernel=once(kernel,'        bank_checks++;','''        if(pos==from){
            a->fence=fence;a->pos=pos+5;return true;
        }
        bank_checks++;''')
kernel+='\n'+(tools/'manet-z21-panel-test.inc').read_text()
board=ctx['scope']['root']
input_src=(board/'input.c').read_text()
dispatch=input_src[input_src.index("    if(cmd==_IOWR('H',"):input_src.index("    if (cmd==_IOW('H',44,struct zd_batch)")]
assert (stage/'manet-z21-planes.h').read_text().strip()==ctx['abi']
if triple:
    parts=runpy.run_path(str(tools/f'manet-{variant}-user.py'))['inputs']()
    for name in parts:
        assert (stage/name).read_bytes()==parts[name]
else:
    assert (stage/'manet-z21-client.inc').read_bytes()==(tools/'manet-z21-client.inc').read_bytes()
macros=r"""
#include <errno.h>
#undef _IOW
#undef _IOR
#undef _IOWR
#define _IOW(g,n,t) (0x80000000UL | (sizeof(t)<<16) | ((g)<<8) | (n))
#define _IOR(g,n,t) (0x40000000UL | (sizeof(t)<<16) | ((g)<<8) | (n))
#define _IOWR(g,n,t) (0xc0000000UL | (sizeof(t)<<16) | ((g)<<8) | (n))
"""
kernel+=macros+r"""
unsigned manet_z16_window=1, allowed=1, broken, intr;
static int manet_z16_reader(void){return allowed;}
static int dispatch(unsigned long cmd,void *data){
"""+dispatch+r"""
    return ENOTTY;
}
void start_device(void){
    head=382;
    assert(d30_map());d30_available=true;manet_phase37=4;
    layers[0]=(struct d30_input){{828,1792,0,0,1440,3200},(const uint8_t*)input,3360,4};
    setup_panel();
}
void stop_device(void){d30_unmap();free((void*)memory);}
void tick_device(unsigned seq){
    unsigned ix=(seq-1)&1;
    assert(ca21_bank==2 && run(300+seq,4)==1);
    assert(ca21_bank==4 && v_slots[ix].ok && d30.commands==5 && reply.commands==5);
    assert(reply.fence==0x3800+seq && reply.checks==143 && reply.samples==16 && !reply.mismatch);
    if(!broken)check_panel(4);
}
int fake_io(int fd,unsigned long cmd,void *payload){
    union buf {struct ca21_pack tx; struct ca21_out rx; struct ca21_live live;} msg;
    unsigned bytes=(cmd>>16)&8191;
    assert(fd==19 && bytes && bytes<=sizeof(msg));
    memset(&msg,0,sizeof(msg));
    if(cmd&0x80000000u)memcpy(&msg,payload,bytes);
    if(intr && ((cmd&255)==47 && msg.tx.index==14 || (cmd&255)==48 && ca21_get==7)){
        intr=0;errno=EINTR;return -1;
    }
    int err=dispatch(cmd,&msg);
    if(err){errno=err;return -1;}
    if((cmd&255)==46){
        if(broken==1)msg.live.output[124]^=1;
        if(broken==2)msg.live.fence++;
        if(broken==3)msg.live.layers.bottom[252]^=1;
    }
    if((cmd&255)==48 && msg.rx.index==12){
        if(broken==4)msg.rx.output[5][251]^=1;
        if(broken==5)msg.rx.frame++;
        if(broken==6)msg.rx.sid++;
        if(broken==7)msg.rx.index--;
        if(broken==8)msg.rx.fence++;
    }
    if(cmd&0x40000000u)memcpy(payload,&msg,bytes);
    return 0;
}
"""
staged=(stage/'manet-z16f1-client.inc').read_text()
subset=staged[staged.index('extern int zf_candidate'):staged.index('/* A separate reader owns ioctl')]
if profile:
    # The linked ARM instructions are checked separately by the pixel suite.
    subset=once(subset,'#include "manet-z21-over.h"', '''#define ca21_over zf_over
static struct { unsigned numer,denom; } timebase={1,1};''')
client=r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
#include <stdbool.h>
#include <pthread.h>
#include <sys/types.h>
#include "manet-z16d-row.h"
extern unsigned manet_z16_window,allowed,broken,intr;
extern int fake_io(int,unsigned long,void *);
extern void tick_device(unsigned),start_device(void),stop_device(void);
extern void feed_row(unsigned,const void *),finish_panel(void);
#define ioctl fake_io
#define say printf
static uint64_t clock_count=2000;
static uint64_t mach_absolute_time(void){return clock_count++;}
static uint64_t micros(uint64_t x){return x;}
"""+macros+subset+r"""
int zf_candidate(const uint8_t *a){
    for(unsigned i=3;i<1024;i+=4)if(a[i] && a[i]!=255)return 1;
    return 0;
}
void zf_over(const uint8_t *a,const uint8_t *b,uint8_t *out,unsigned n){
    for(unsigned i=0;i<n;i++){
        unsigned alpha=255-a[i*4+3];
        for(unsigned j=0;j<4;j++){
            unsigned x=i*4+j;
            unsigned v=a[x]+((unsigned)b[x]*alpha+127)/255;
            out[x]=v>255?255:v;
        }
    }
}
ssize_t ZB_ORIG(const zb_buf *a,const zb_buf *b,const zb_buf *o,uint32_t flags){
    assert(flags==16);zf_over(a->data,b->data,o->data,256);return 0;
}
static struct ca21_planes pair(unsigned q){
    struct ca21_planes p;
    for(unsigned i=0;i<256;i++){
        p.top[i]=0x80000000u|((i+q)&127)<<8|(q&127);
        p.bottom[i]=0xff000000u|((i*31+q*257)&0xffffffu);
    }
    return p;
}
static void blend(unsigned seed,unsigned ticket,int alias,int mutate,unsigned use){
    struct ca21_planes p=pair(seed);
    uint32_t expected[256],o[256]={0};
    if(mutate==1)p.top[12]^=1;
    if(mutate==2)p.bottom[173]^=1;
    zf_over((void*)p.top,(void*)p.bottom,(void*)expected,256);
    unsigned before=ca21_served;
    zb_buf a={p.top,1,256,1024},b={p.bottom,1,256,1024};
    zb_buf out={alias==1?p.top:alias==2?p.bottom:o,1,256,1024};
    zb_attempts=ticket;
    assert(!zb_blend(&a,&b,&out,16));
    assert(!memcmp(expected,out.data,1024) && ca21_served==before+use);
    if(use)feed_row(before,out.data);
}
int main(int argc,char **argv){
    start_device();
    zb_status=5;zd_fd=19;zb_active=zb_accel=1;
    broken=argc==2?atoi(argv[1]):0;
    if(broken && broken<4){
        blend(98,7,2,0,0);
        assert(ca21_bad==1 && !ca21_used && !ca21_served);
        puts("PASS direct corruption uses reference");stop_device();return 0;
    }
    struct ca21_live job={.tag=1,.layers=pair(1)};
    allowed=0;assert(ioctl(19,_IOWR('H',46,struct ca21_live),&job)<0 && errno==EPERM);allowed=1;
    manet_z16_window=2;assert(ioctl(19,_IOWR('H',46,struct ca21_live),&job)<0 && errno==EPERM);
    manet_z16_window=1;
    for(unsigned i=0;i<3;i++){
        blend(300+i,7+128*i,i,0,1);
        clock_count+=81000;
    }
    assert(ca21_tried==3 && ca21_used==3 && !ca21_bad);
    for(unsigned i=0;i<78;i++)blend(i,39+i*128,i%3,0,0);
    assert(ca21_state==2 && ca21_count==78);
    intr=1;ca21_poll();assert(!intr && ca21_state==2 && ca21_tx==14);
    ca21_poll();ca21_poll();assert(ca21_state==3 && !ca21_rx && !ca21_ready);
    tick_device(2);zf_window(4,4);manet_z16_window=2;
    intr=1;ca21_poll();assert(!intr && ca21_rx==7 && !ca21_ready);
    ca21_poll();
    if(broken){
        assert(ca21_state==4 && ca21_bad && !ca21_ready && !ca21_banks);
        blend(77,0,0,0,0);
        puts("PASS partial or incorrect bank cannot publish");stop_device();return 0;
    }
    assert(!ca21_bad && ca21_ready==78 && ca21_banks==1 && ca21_state==0);
    for(unsigned a=0;a<3;a++)blend(77,0,a,0,1);
    /* These flips do not change any word read by the partial key. */
    blend(77,1,0,1,0);blend(77,2,1,2,0);
    blend(999,7,1,0,0);assert(ca21_tried==3 && ca21_hits==3 && !ca21_count);
    finish_panel();stop_device();
    puts("PASS staged z21 client/driver loopback, in-place blending, ownership, closed phase, EINTR, EAGAIN, collisions");
}
"""
if triple:
    kernel=kernel.replace('(cmd&255)==46','(cmd&255)==49')
    kernel=once(kernel,'        if(broken==1)', '''        if(msg.live.third){
            assert(ca21a_stacks && ca21a_pixels);
            if(broken==9)msg.live.outer[4]^=1;
            if(broken==10)msg.live.output[65]^=1;
            if(broken==11)msg.live.third=0;
        }
        if(broken==1)''')
    client=client.replace("_IOWR('H',46,","_IOWR('H',49,")
    client=once(client,'int main(int argc,char **argv){',
                (tools/'manet-z21a-chain-test.inc').read_text()+'\nint main(int argc,char **argv){')
    client=once(client,'    if(broken && broken<4){','''    if(broken>=9){chain_test();stop_device();return 0;}
    if(broken && broken<4){''')
    client=once(client,'        blend(300+i,','        zf_window(i+1,i);blend(300+i,')
    client=once(client,'clock_count+=81000;', 'clock_count+=121000;')
if profile:
    # Repeat each chain case with the asynchronous queue closed to new samples.
    client=once(client,'static void chain_test(void){','''static unsigned use_arm;
static void chain_test(void){''')
    client=once(client,'    zb_attempts=39;', '''    zb_attempts=use_arm?13:39;
    if(use_arm){zf_window(4,3);zc_group=2;ca21_state=3;}''')
    client=once(client,'assert(ca21_count==1 &&','assert(ca21_count==!use_arm && zp_armed==use_arm &&')
    client=once(client,'if(broken>=9){chain_test();','''if(broken>=9){
        if(broken>=19){use_arm=1;broken-=10;}
        chain_test();
        if(use_arm)assert(zp_fixed()>=1 && zp_assigned>=1 && zp_workers[0].timing[6].calls>=1);''')
with tempfile.TemporaryDirectory() as td:
    folder=Path(td)
    files=[folder/'driver.c',folder/'client.c']
    for path,src in zip(files,(kernel,client)):
        path.write_text(src)
    exe=folder/'loopback'
    subprocess.run(['gcc','-std=c11','-O2','-pthread','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-I',stage,'-I',tools,*files,'-o',exe],check=True)
    for k in range(29 if profile else 19 if triple else 9):subprocess.run([exe,str(k)],check=True,timeout=45)
