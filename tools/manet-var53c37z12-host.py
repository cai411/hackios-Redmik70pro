"""Compile the generated z12 IOUserClient against the local ABI and z10 IOKit fixture."""
import runpy
import argparse
import subprocess
import tempfile
from pathlib import Path

tools = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--dedicated', action='store_true')
dedicated = parser.parse_args().dedicated
version = 'z12a' if dedicated else 'z12'
drivers = Path.home()/f'manet-build/var53c37{version}-clean/hk/drivers'
fb = (drivers/'iokit/MiniIOMobileFramebuffer.cpp').read_text()
client = fb[fb.index('static uint64_t z10_ids'):fb.index('static void publishManetInfo')]
expected = (tools/'manet-var53c37z12-client.inc').read_text().strip()
if dedicated:
    expected = runpy.run_path(str(tools/'manet-var53c37z12a-board.py'))['dedicated'](expected)
assert expected in client
fixture = runpy.run_path(str(tools/'manet-var53c37z10-host.py'))['source']
stub = fixture.split('static uint64_t z10_ids')[0].replace(
    'struct IOUserClient:IOService {',
    'struct IOUserClient:IOService { int held=0; void retain(){++held;} void release(){assert(held>0);--held;}')
packet = (tools/'manet-var53c.h').read_text()
packet = packet[packet.index('static uint32_t c53_pkt'):packet.index('static bool c53_send')]
src = stub + packet + r'''
#include "NativeAdrenoABI.h"
static int task;
static task_t current_task(){return &task;}
static bool IOLockTryLock(IOLock *lock){return lock->try_lock();}
static unsigned calls,completion;
static uint32_t *shared;
extern "C" unsigned manet_z11_copy(uintptr_t table,uintptr_t src,uintptr_t dst,const uint32_t *snapshot){
    assert(src && dst && src!=dst && snapshot!=shared);
    for(unsigned i=448-IB_BYTES/4096;i<448;++i)assert(!((uint64_t*)table)[1024+i]);
    shared[1]=1;
    assert(snapshot[1]==1024);
    ++calls;
    return completion;
}
''' + client + r'''
int main(){
    z11Lock=IOLockAlloc();
    for(int mode=0;mode<4;mode++){
        manet_z8_serial=1;
        z10_ids=0;
        calls=0;
        bool pooled=mode==3;
        completion=(mode==0 || pooled)?0:5;
        ManetInfoClient owner,aux,other;
        assert(owner.initWithTask(&task,nullptr,0x4147,nullptr));
        assert(aux.initWithTask(&task,nullptr,0x4147,nullptr));
        assert(other.initWithTask(&other,nullptr,0x4147,nullptr));
        uint64_t reply[2]={};
        auto call=[&](ManetInfoClient &c,const void *p,unsigned bytes,unsigned out){
            IOExternalMethodArguments a{};
            a.structureInput=p;
            a.structureInputSize=bytes;
            a.structureOutput=out?reply:nullptr;
            a.structureOutputSize=out;
            return c.externalMethod(0,&a,nullptr,nullptr,nullptr);
        };
        auto header=[](uint64_t m){return (m<<32)|0x4e544e4c;};
        uint64_t create[]={header(11),0};
        assert(!call(owner,create,16,8) && reply[0]==2);
        IOMemoryDescriptor *mem[3]={};
        uint64_t capacity=pooled?262144:IB_BYTES;
        uint64_t addr[]={0x1001e0000,0x1001c0000,0x1001c0000-capacity};
        for(unsigned i=0;i<3;i++){
            uint64_t handle=i+1,alloc[]={header(2),i==2?capacity:131072u,14};
            assert(!call(owner,alloc,24,8) && reply[0]==handle);
            uint64_t map[]={header(13),handle};
            assert(!call(owner,map,16,16));
            IOOptionBits opt=0;
            assert(!owner.clientMemoryForType(reply[0],&opt,&mem[i]));
            uint64_t stage[]={header(3),handle,addr[i],3,2};
            assert(!call(owner,stage,40,8));
        }
        shared=(uint32_t *)mem[2]->data;
        for(unsigned j=0;j<24;++j){
            uint32_t packet[]={c53_pkt(0x75,5),1024,0x1e4000+j*4096,1,0x1c4000+j*4096,1};
            memcpy(shared+6*j,packet,24);
        }
        struct Wire {
            uint64_t header;
            NativeAdrenoAbiSubmitManifestFlexHdr flex;
            NativeAdrenoAbiSubmitBuffer ib;
            NativeAdrenoAbiSubmitAccess access[2];
        } wire={header(21),{1,2,7,0,2,0,0,1},{3,addr[2],576},{{1,4,0x40000018,0},{2,4,0x80000018,0}}};
        static_assert(sizeof(wire)==128);
        auto &c=mode==2?owner:aux;
        uint64_t wait[]={header(6),5,0};
        assert(call(c,wait,24,0));
        assert(call(other,&wire,128,8));
        for(unsigned i=0;i<136;++i)if(i!=128)assert(call(c,&wire,i,8));
        assert(call(c,&wire,128,0) && call(c,&wire,128,16));
        for(unsigned i=8;i<128;++i){
            auto &byte=((unsigned char*)&wire)[i];
            byte^=1;
            assert(call(c,&wire,128,8));
            byte^=1;
        }
        for(unsigned i=0;i<144;++i){
            shared[i]^=1;
            assert(call(c,&wire,128,8));
            shared[i]^=1;
        }
        assert(!calls);
        reply[0]=0;
        assert((call(c,&wire,128,8)==0)==(completion==5));
        assert(reply[0]==completion);
        assert(call(c,&wire,128,8) && calls==(pooled?0u:1u));
        for(uint64_t timeout:{0,1000000000}){
            wait[2]=timeout;
            assert((call(c,wait,24,0)==0)==(completion==5));
            assert(call(c,wait,16,0) && call(c,wait,24,8));
        }
        assert(call(mode==2?aux:owner,wait,24,0));
        for(unsigned i:{0,4,6}){wait[1]=i;assert(call(c,wait,24,0));}
        for(auto p:mem)p->release();
        for(auto p:{&aux,&other,&owner}){p->clientClose();p->free();}
        assert(!owner.held && !z11Owner && !live && !z10_active);
    }
    IOLockFree(z11Lock);
    puts("z12 ABI, lengths, 120 manifest bytes, 144 IB words, snapshot, failure, fence, replay and cleanup OK");
}
'''
with tempfile.TemporaryDirectory() as td:
    for cc in ('g++','clang++-21'):
        exe=Path(td)/cc
        subprocess.run([cc,'-std=c++17',f'-DIB_BYTES={131072 if dedicated else 16384}',
                        '-I/mnt/d/ios/work/ref-adreno740','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=src,text=True,check=True)
        subprocess.run([exe],check=True)
