/* Exercise the actual read-only implementation without an IOKit runtime. */
#include <cstdint>
#include <cstring>
#include <cassert>
using UInt32=uint32_t;
using task_t=void*;
using IOReturn=int;
enum {kIOReturnSuccess=0,kIOReturnBadArgument=1,kIOReturnUnsupported=2};
struct OSDictionary {};
struct OSObject {};
struct IOExternalMethodDispatch {};
struct IOExternalMethodArguments {
    const void *structureInput;
    uint32_t structureInputSize;
    void *structureOutput;
    uint32_t structureOutputSize;
    uint32_t scalarInputCount,scalarOutputCount;
    void *structureInputDescriptor,*structureOutputDescriptor;
};
struct IOService {
    virtual ~IOService()=default;
    virtual bool start(IOService*) {return true;}
    bool init(){return true;}
    bool attach(IOService*){return true;}
    void detach(IOService*){}
    bool setProperty(const char*,const char*){return true;}
    void setName(const char*){}
    void registerService(){}
};
struct IOUserClient:IOService {
    virtual bool initWithTask(task_t,void*,UInt32,OSDictionary*){return true;}
    virtual int clientClose()=0;
    virtual int externalMethod(uint32_t,IOExternalMethodArguments*,IOExternalMethodDispatch*,OSObject*,void*)=0;
    void terminate(){}
};
#define OSDeclareDefaultStructors(x)
#define OSDefineMetaClassAndStructors(x,y)
#define OSDynamicCast(t,p) dynamic_cast<t*>(p)
#define OSTypeAlloc(t) new t
#define OSSafeReleaseNULL(p) delete p
#define kIOUserClientClassKey "IOUserClientClass"
#define IOLog(...) ((void)0)
#define MANET_DT_CHIP 0x43051401u
#include "manet-var53c37z7-info.inc"
int main(){
    AGXAccelerator gpu;
    IOService other;
    publishManetInfo(&other);
    ManetInfoClient c;
    assert(!c.initWithTask(nullptr,nullptr,0,nullptr));
    assert(c.initWithTask(nullptr,nullptr,0x4147,nullptr));
    assert(!c.start(&other) && c.start(&gpu));
    uint32_t in[]={0x4e544e4c,0xffffffff};
    uint32_t out[17]={};
    IOExternalMethodArguments a{};
    a.structureInput=in;a.structureInputSize=8;
    auto call=[&](unsigned sel=0){return c.externalMethod(sel,&a,nullptr,nullptr,nullptr);};
    assert(call()==0);
    a.structureOutput=out;
    for(unsigned i=0;i<=22;i++){
        in[1]=i;
        for(unsigned n=0;n<=68;n++){
            memset(out,0xa5,sizeof(out));
            a.structureOutputSize=n;
            bool ok=(i==1 && n==24)||(i==15 && n==64);
            assert((call()==0)==ok);
            if(ok && i==1)assert(out[0]==2 && out[5]==0);
            if(ok && i==15)assert(out[0]==MANET_DT_CHIP && out[1]==0x300000 && out[15]==0);
            for(unsigned j=ok?n/4:0;j<17;j++)assert(out[j]==0xa5a5a5a5);
        }
    }
    in[1]=15;a.structureOutputSize=64;
    assert(call(1)!=0);
    in[0]=0;assert(call()!=0);in[0]=0x4e544e4c;
    a.structureInputSize=7;assert(call()!=0);a.structureInputSize=8;
    a.structureOutputDescriptor=out;assert(call()!=0);a.structureOutputDescriptor=nullptr;
    a.structureOutput=nullptr;assert(call()!=0);
    assert(!c.clientClose());
}
