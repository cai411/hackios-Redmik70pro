"""Compile the generated z14 IOUserClient against the local ABI and z10 IOKit fixture."""
import runpy
import subprocess
import tempfile
from pathlib import Path

tools = Path(__file__).resolve().parent
version = 'z15'
dedicated = True
drivers = Path.home()/f'manet-build/var53c37{version}-clean/hk/drivers'
fb = (drivers/'iokit/MiniIOMobileFramebuffer.cpp').read_text()
client = fb[fb.index('static uint64_t z10_ids'):fb.index('static void publishManetInfo')]
templates = fb[fb.index('static const uint32_t z15_second[]='):fb.index('static uint64_t z10_ids')]
fixture = runpy.run_path(str(tools/'manet-var53c37z10-host.py'))['source']
stub = fixture.split('static uint64_t z10_ids')[0].replace(
    'struct IOUserClient:IOService {',
    'struct IOUserClient:IOService { int held=0; void retain(){++held;} void release(){assert(held>0);--held;}')
packet = (tools/'manet-var53c.h').read_text()
packet = packet[packet.index('static uint32_t c53_pkt'):packet.index('static bool c53_send')]
src = stub + packet + templates + r'''
#include "NativeAdrenoABI.h"
static int task;
static task_t current_task(){return &task;}
static bool IOLockTryLock(IOLock *lock){return lock->try_lock();}
static unsigned calls,completion;
static uint32_t *shared;
extern "C" unsigned manet_z11_copy(uintptr_t table,uintptr_t src,uintptr_t dst,const uint32_t *snapshot,unsigned frame){
    assert(frame==calls+1 && (frame==1 || frame==2));
    assert(snapshot==(frame==1?z14_ib:z15_second));
    assert(src && dst && src!=dst && snapshot!=shared);
    for(unsigned i=448-IB_BYTES/4096;i<448;++i)assert(!((uint64_t*)table)[1024+i]);
    shared[1]=1;
    assert(snapshot[1]==0);
    ++calls;
    return completion;
}
''' + client + r'''
int main(){
    z11Lock=IOLockAlloc();
    for(int mode=0;mode<5;mode++){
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
        memcpy(shared,z14_ib,sizeof(z14_ib));
        struct Wire {
            uint64_t header;
            NativeAdrenoAbiSubmitManifestFlexHdr flex;
            NativeAdrenoAbiSubmitBuffer ib;
            NativeAdrenoAbiSubmitAccess access[2];
        } wire={header(21),{1,2,7,0,2,0,0,1},{3,addr[2],3980},{{1,4,0x40000001,0},{2,4,0x80000004,0}}};
        static_assert(sizeof(wire)==128);
        auto &c=owner;
        uint64_t wait[]={header(6),5,0};
        assert(call(c,wait,24,0));
        assert(call(other,&wire,128,8));
        assert(call(aux,&wire,128,8));
        for(unsigned i=0;i<136;++i)if(i!=128)assert(call(c,&wire,i,8));
        assert(call(c,&wire,128,0) && call(c,&wire,128,16));
        for(unsigned i=8;i<128;++i){
            auto &byte=((unsigned char*)&wire)[i];
            byte^=1;
            assert(call(c,&wire,128,8));
            byte^=1;
        }
        for(unsigned i=0;i<995;++i){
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
        assert(call(aux,wait,24,0));
        for(unsigned i:{0,4,6}){wait[1]=i;assert(call(c,wait,24,0));}
        if(completion==5) {
            // Stale/early requests and every one-bit change in the second snapshot.
            wait[1]=6; assert(call(c,wait,24,0));
            uint64_t *seq=(uint64_t *)((uint8_t *)&wire+48);
            uint64_t two=2;
            memcpy(seq,&two,8);
            memcpy(shared,z14_ib,sizeof(z14_ib));
            assert(call(c,&wire,128,8));
            memcpy(shared,z15_second,sizeof(z15_second));
            for(unsigned i=0;i<995;++i){
                shared[i]^=1;
                assert(call(c,&wire,128,8));
                shared[i]^=1;
            }
            assert(calls==1);
            completion=mode==4?0:6;
            reply[0]=0;
            assert((call(c,&wire,128,8)==0)==(completion==6));
            assert(reply[0]==completion && calls==2);
            assert(call(c,&wire,128,8));
            uint64_t three=3;memcpy(seq,&three,8);
            assert(call(c,&wire,128,8));
            for(auto f:{4,5,6,7}){
                wait[1]=f;
                assert((call(c,wait,24,0)==0)==(f==5 || (f==6 && completion==6)));
            }
        }
        for(auto p:mem)p->release();
        for(auto p:{&aux,&other,&owner}){p->clientClose();p->free();}
        assert(!owner.held && !z11Owner && !live && !z10_active);
    }
    IOLockFree(z11Lock);
    puts("z15 paired ABI, lengths, 120 manifest bytes, 2x995 IB words, snapshot, failure, fence, replay and cleanup OK");
}
'''
with tempfile.TemporaryDirectory() as td:
    for cc in ('g++','clang++-21'):
        exe=Path(td)/cc
        subprocess.run([cc,'-std=c++17',f'-DIB_BYTES={131072 if dedicated else 16384}',
                        '-I/mnt/d/ios/work/ref-adreno740','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=src,text=True,check=True)
        subprocess.run([exe],check=True)
