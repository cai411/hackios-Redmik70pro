/* Logical clients only. The board worker retains sole ownership of hardware.
 * The reserved address interval [4 GiB,4 GiB+2 MiB) has no descriptors. */
extern "C" void manet_z8_status(uint64_t *snapshot);
static uint64_t manet_z8_serial;
class AGXAccelerator : public IOService {
    OSDeclareDefaultStructors(AGXAccelerator);
};
OSDefineMetaClassAndStructors(AGXAccelerator, IOService);

class ManetInfoClient : public IOUserClient {
    OSDeclareDefaultStructors(ManetInfoClient);
    // 0 = idle, UINT64_MAX = closed. No references to DMA state are stored.
    uint64_t queue;
    IOReturn dispatchInfo(uint32_t method, uint64_t payload, void *out) {
        uint32_t words[16]={};
        switch (method) {
        case 1:
            words[0]=2;
            words[1]=39;
            words[2]=36;
            memcpy(out,words,24);
            return kIOReturnSuccess;
        case 15:
            words[0]=MANET_DT_CHIP;
            words[1]=0x300000;
            words[2]=0x1000000;
            words[4]=0xfffff000;
            words[5]=0x1ffff;
            words[7]=1;
            words[8]=0x200000;
            words[13]=4;
            memcpy(out,words,64);
            return kIOReturnSuccess;
        case 11: {
            if(payload) return kIOReturnBadArgument;
            uint64_t idle=0;
            uint64_t serial=__atomic_add_fetch(&manet_z8_serial,1,__ATOMIC_RELAXED);
            if(!serial || serial==~0ULL ||
               !__atomic_compare_exchange_n(&queue,&idle,serial,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
                return kIOReturnNotReady;
            memcpy(out,&serial,8);
            IOLog("manet-z8k: create=%llu\n",(unsigned long long)serial);
            return kIOReturnSuccess;
        }
        case 8: {
            uint64_t id=__atomic_load_n(&queue,__ATOMIC_ACQUIRE);
            if(!id || id==~0ULL)return kIOReturnNotReady;
            uint64_t status[2]={};
            manet_z8_status(status);
            memcpy(out,status,16);
            return kIOReturnSuccess;
        }
        case 12: {
            if(!payload || payload==~0ULL ||
               !__atomic_compare_exchange_n(&queue,&payload,0,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
                return kIOReturnBadArgument;
            IOLog("manet-z8k: retire=%llu auto=0\n",(unsigned long long)payload);
            return kIOReturnSuccess;
        }
        default: return kIOReturnUnsupported;
        }
    }
public:
    bool initWithTask(task_t task, void *sid, UInt32 type, OSDictionary *props) override {
        queue=0;
        return type==0x4147 && IOUserClient::initWithTask(task,sid,type,props);
    }
    bool start(IOService *provider) override {
        return OSDynamicCast(AGXAccelerator,provider) && IOUserClient::start(provider);
    }
    IOReturn clientClose() override {
        uint64_t old=__atomic_exchange_n(&queue,~0ULL,__ATOMIC_ACQ_REL);
        if(old && old!=~0ULL)IOLog("manet-z8k: retire=%llu auto=1\n",(unsigned long long)old);
        if(old!=~0ULL)terminate();
        return kIOReturnSuccess;
    }
    IOReturn externalMethod(uint32_t selector, IOExternalMethodArguments *a,
        IOExternalMethodDispatch *, OSObject *, void *) override {
        if (selector || !a || !a->structureInput || a->structureInputSize<8 ||
            a->scalarInputCount || a->scalarOutputCount || a->structureInputDescriptor ||
            a->structureOutputDescriptor) return kIOReturnBadArgument;
        if (__atomic_load_n(&queue,__ATOMIC_ACQUIRE)==~0ULL) return kIOReturnNotReady;
        uint32_t hdr[2];
        memcpy(hdr,a->structureInput,8);
        if(hdr[0]!=0x4e544e4c)return kIOReturnUnsupported;
        unsigned in=8,out=0;
        switch(hdr[1]){
            case 0xffffffffu: break;
            case 1:out=24;break;
            case 15:out=64;break;
            case 11:in=16;out=8;break;
            case 8:out=16;break;
            case 12:in=16;break;
            default:return kIOReturnUnsupported;
        }
        if(a->structureInputSize!=in || a->structureOutputSize!=out ||
            (out && !a->structureOutput))return kIOReturnBadArgument;
        if(hdr[1]==0xffffffffu)return kIOReturnSuccess;
        uint64_t payload=0;
        if(in==16)memcpy(&payload,(const uint8_t *)a->structureInput+8,8);
        return dispatchInfo(hdr[1],payload,a->structureOutput);
    }
};
OSDefineMetaClassAndStructors(ManetInfoClient, IOUserClient);
