"""Compile the actual z10 client with a retaining IOKit stand-in."""
from pathlib import Path
import subprocess as sp,runpy,tempfile
tools=Path(__file__).resolve().parent
base=(tools/'manet-var53c37z7-host.cpp').read_text().split('#include "manet-var53c37z7-info.inc"')[0]
base=base.replace('struct IOUserClient:','struct IOMemoryDescriptor; using IOOptionBits=unsigned; struct IOUserClient:').replace(
    'virtual int clientClose()', 'virtual int clientMemoryForType(UInt32,IOOptionBits*,IOMemoryDescriptor**)=0; virtual void free(){} virtual int clientClose()')
source=base+r'''
#undef IOLog
#include <cstdio>
#include <mutex>
#include <initializer_list>
static void IOLog(const char*,...){}
using IOByteCount=size_t;
using IOLock=std::mutex;
static IOLock* IOLockAlloc(){return new std::mutex;}
static void IOLockLock(IOLock *p){p->lock();}
static void IOLockUnlock(IOLock *p){p->unlock();}
static void IOLockFree(IOLock *p){delete p;}
enum { kIOReturnNotReady=3,kIOReturnNoMemory,kIOReturnNoResources,kIOMemoryMapperNone,
       kernel_task,kIODirectionInOut,kIOMemoryKernelUserShared };
int live,badPA,failAlloc;
struct IOMemoryDescriptor {
    unsigned refs=1;
    unsigned char *data;
    unsigned len;
    unsigned getRetainCount(){return refs;}
    void retain(){++refs;}
    void release(){if(!--refs){--live;delete[] data;delete this;}}
    uint64_t getPhysicalSegment(unsigned offset,IOByteCount *span,int){
        *span=len-offset;
        if(badPA && offset==8192 && len>16384)return 0;
        return 0x90000000+offset;
    }
    void* getBytesNoCopy(){return data;}
    static IOMemoryDescriptor* inTaskWithOptions(int,int,unsigned n,int){
        if(failAlloc && !--failAlloc)return nullptr;
        ++live;
        auto p=new IOMemoryDescriptor;
        p->data=new unsigned char[n];p->len=n;memset(p->data,0xa5,n);return p;
    }
};
using IOBufferMemoryDescriptor=IOMemoryDescriptor;
extern "C" void manet_z8_status(uint64_t *p){p[0]=p[1]=0;}
''' + runpy.run_path(str(tools/'manet-var53c37z10-board.py'))['client']() + r'''
int main(){
    ManetInfoClient x,y;
    IOExternalMethodArguments a{};
    uint64_t out[9]={};
    auto call=[&](ManetInfoClient& c,unsigned method,unsigned bytes,uint64_t id=0,uint64_t v=0,
                  uint64_t perm=3,uint64_t attr=2,unsigned overrideLength=0){
        uint64_t req[5]={((uint64_t)method<<32)|0x4e544e4c,id,v,perm,attr};
        a.structureInput=req;
        a.structureInputSize=overrideLength?overrideLength:(method==3?40:(method==2||method==14)?24:method==1?8:16);
        a.structureOutputSize=bytes;a.structureOutput=bytes?out:nullptr;
        return c.externalMethod(0,&a,nullptr,nullptr,nullptr);
    };
    uint64_t va=0x100000000;
    for(auto c:{&x,&y}){
        assert(c->initWithTask(nullptr,nullptr,0x4147,nullptr));
        assert(!call(*c,1,24)&&out[2]==262144);
        assert(call(*c,2,8,131072,12));
        assert(!call(*c,11,8));
    }
    for(unsigned n=1;n<=48;++n)if(n!=24)assert(call(x,2,8,131072,12,3,2,n));
    for(auto n:{0,1,4095,262145,266240})assert(call(x,2,8,n,12));
    for(auto align:{11,15,25})assert(call(x,2,8,4096,align));
    for(int j:{1,2}){failAlloc=j;assert(call(x,2,8,131072,12)&&!live&&!z10_active);}
    assert(!call(x,2,8,131072,12));auto h=out[0];
    assert(call(y,13,16,h)&&call(y,4,0,h));
    assert(!call(x,13,16,h)&&out[1]==131072);
    auto token=out[0]; assert(token&&call(x,13,16,h)&&call(x,4,0,h));
    IOOptionBits opt=0;
    IOMemoryDescriptor *m=nullptr;
    assert(y.clientMemoryForType(token,&opt,&m));
    assert(!x.clientMemoryForType(token,&opt,&m));
    for(unsigned j=0;j<m->len;j++)assert(!m->data[j]);
    assert(call(x,3,8,h,va-4096)&&call(x,3,8,h,va+1)&&call(x,3,8,h,va+0x200000));
    assert(call(x,3,8,h,va,1)&&call(x,3,8,h,va,3,0x100000002));
    badPA=1;assert(call(x,3,8,h,va));badPA=0;
    assert(!call(x,3,8,h,va)&&out[0]==va&&call(x,3,8,h,va));
    assert(!call(x,2,8,131072,12));auto h2=out[0];
    assert(!call(x,13,16,h2));auto t2=out[0];
    IOMemoryDescriptor *n=nullptr;
    assert(!x.clientMemoryForType(t2,&opt,&n)&&n!=m);
    assert(call(x,3,8,h2,va+4096)&&!call(x,3,8,h2,va+131072));
    assert(call(x,14,0,h,t2)&&call(x,14,0,h,token+(1ULL<<32)));
    assert(!call(x,12,0,1)&&call(x,2,8,4096,12));
    m->release();
    assert(!call(x,14,0,h,token)&&x.clientMemoryForType(token,&opt,&m));
    assert(!call(x,4,0,h)&&call(x,4,0,h));
    assert(!x.clientClose()&&live==1&&!z10_active);
    n->release();
    assert(!live);
    for(int i=0;i<4;i++)assert(!call(y,2,8,4096,12));
    assert(call(y,2,8,4096,12)&&call(y,5,0));
    x.free();y.free();assert(!live&&!z10_active);
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    for cc in ('g++','clang++-21'):
        sp.run([cc,'-Wall','-Werror','-std=c++17','-fsanitize=address,undefined','-x','c++','-','-o',exe],
               input=source,text=True,check=True)
        sp.run([exe],check=True)
        print(cc,'z10 passed')
