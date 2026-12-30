"""Only extend the exact z10 tree. Keep private copy out of all other versions."""
from pathlib import Path
import sys
tools=Path(__file__).resolve().parent
def one(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
def client(s):
    s=one(s,'static unsigned z10_active;', '''static unsigned z10_active;
class ManetInfoClient;
static IOLock *z11Lock;
static ManetInfoClient *z11Owner;
extern "C" unsigned manet_z11_copy(uintptr_t,uintptr_t,uintptr_t);''')
    s=one(s,'    IOLock *guard;', '    IOLock *guard;\n'+(tools/'manet-var53c37z11-client.inc').read_text())
    s=one(s,'        b.va=va;', '        b.va=va;\n        z11Offer();')
    s=one(s,'        if(b.va)memset','        z11Forget();\n        if(b.va)memset')
    s=one(s,'guard=nullptr;queue=0;tables=nullptr;','guard=nullptr;queue=0;tables=nullptr;z11Task=task;')
    s=one(s,'        unsigned in=8,out=0;', '''        if(hdr[1]==0x5a110001u){
            if(a->structureInputSize!=8 || a->structureOutputSize)return kIOReturnBadArgument;
            return z11Request();
        }
        unsigned in=8,out=0;''')
    return s.replace('No DMA publication or submission.', 'One fixed copy for the same task in z11.')
def stage(board):
    old=Path.home()/'manet-build/var53c37z10-clean/hk/drivers'
    fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
    y=board/'manet-var53b5y.h'
    ring=board/'manet-var53c1-ring.h'
    w=board/'manet-var53c20-worker.h'
    for f in (fb,y,ring,w,board/'manet-var53c19-service.h',board/'manet-var53c17-stop.h',
              board/'manet-var53c18-rebind.h'):
        if f.read_bytes()!=(old/f.parent.name/f.name).read_bytes():raise ValueError(f)
    a='static void publishManetInfo(IOService *provider) {'
    fb.write_text(one(client(fb.read_text()),a,a+'\n    z11Lock=IOLockAlloc();'))
    y.write_text('static uint64_t z11_branch;\nstatic unsigned z11_fence;\n'+
        one(y.read_text(),'if(i==1)want=y5_pa(1)|3;', 'if(i==1)want=y5_pa(1)|3;\n        if(i==4)want=z11_branch;'))
    r=ring.read_text()
    a='    if(c16_warm==3 && c24a_wait_pair(a)){'
    r=one(r,a,'''    if(c16_warm==4 && z11_branch){
        if(!src || !c53_ready(a) || z11_fence)return false;
        c13_sync(src);
        for(unsigned row=0;row<32;row++)for(unsigned j=0;j<4;j++)
            src[row*832+828+j]=0xa5cc0000u+4*row+j;
        c13_sync(src);
        for(unsigned j=0;j<24;j++){
            unsigned offset=16384+4096*j;
            c6a_copy(ring+pos,0x1e0000+offset,0x1c0000+offset);
            ring[pos+1]=1024; ring[pos+3]=1; ring[pos+5]=1;
            pos+=6;
        }
        if(pos!=297)return false;
        ring[pos]=c53_pkt(0x10,79);
        memset(ring+pos+1,0,79*4);
        pos=377;
        hakios_say("manet-z11: kick=24 words=24576 src=1001e4000 dst=1001c4000 prior=%u\\\\n",c53_result[1]);
        if(!c1_submit(a,pos,5) || c53_result[1]!=5 || !c53_ready(a))return false;
        z11_fence=5;
        hakios_say("manet-z11: retired=5 r=%u w=%u\\\\n",gx[0x806],gx[0x807]);
    }else if(c16_warm==3 && c24a_wait_pair(a)){''')
    ring.write_text(r)
    a='static void c20_worker(void *arg,wait_result_t result)'
    s=one(w.read_text(),a,(tools/'manet-var53c37z11-worker.h').read_text()+'\n'+a)
    a='    if(!ok)panic("manet-gpu: c20 worker failed; preserve pinned service");'
    w.write_text(one(s,a,a+'\n    if(ok)z11_worker();'))
if __name__=='__main__':
    stage(Path(sys.argv[1]))
