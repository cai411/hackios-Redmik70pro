/* Read-only ABI v2 subset. No GPU ownership, BOs, queues, mappings or plugin keys. */
class AGXAccelerator : public IOService {
    OSDeclareDefaultStructors(AGXAccelerator);
};
OSDefineMetaClassAndStructors(AGXAccelerator, IOService);

class ManetInfoClient : public IOUserClient {
    OSDeclareDefaultStructors(ManetInfoClient);
public:
    bool initWithTask(task_t task, void *sid, UInt32 type, OSDictionary *props) override {
        return type == 0x4147 && IOUserClient::initWithTask(task,sid,type,props);
    }
    bool start(IOService *provider) override {
        if (!OSDynamicCast(AGXAccelerator,provider) || !IOUserClient::start(provider)) return false;
        IOLog("manet-z7k: open=4147\n");
        return true;
    }
    IOReturn clientClose() override {
        terminate();
        return kIOReturnSuccess;
    }
    IOReturn externalMethod(uint32_t selector, IOExternalMethodArguments *a,
        IOExternalMethodDispatch *, OSObject *, void *) override {
        if (selector || !a || !a->structureInput || a->structureInputSize != 8 ||
            a->scalarInputCount || a->scalarOutputCount || a->structureInputDescriptor ||
            a->structureOutputDescriptor) return kIOReturnBadArgument;
        uint32_t hdr[2];
        memcpy(hdr,a->structureInput,sizeof(hdr));
        if (hdr[0]!=0x4e544e4c) return kIOReturnUnsupported;
        if (hdr[1]==0xffffffffu && !a->structureOutputSize) return kIOReturnSuccess;
        if (hdr[1]!=1 && hdr[1]!=15) return kIOReturnUnsupported;
        if (!a->structureOutput || a->structureOutputSize!=(hdr[1]==1 ? 24u : 64u))
            return kIOReturnBadArgument;
        uint32_t words[16]={};
        if (hdr[1]==1) {
            words[0]=2; // no client VA space or allocation capability
        } else {
            words[0]=MANET_DT_CHIP;
            words[1]=0x300000;
            words[2]=0x1000000;
            words[4]=0xfffff000;
            words[5]=0x1ffff;
            words[13]=4;
        }
        memcpy(a->structureOutput,words,a->structureOutputSize);
        IOLog("manet-z7k: method=%u bytes=%u\n",hdr[1],(unsigned)a->structureOutputSize);
        return kIOReturnSuccess;
    }
};
OSDefineMetaClassAndStructors(ManetInfoClient, IOUserClient);

static void publishManetInfo(IOService *provider) {
    AGXAccelerator *s=OSTypeAlloc(AGXAccelerator);
    if (s && s->init() && s->attach(provider)) {
        if (s->start(provider) && s->setProperty(kIOUserClientClassKey,"ManetInfoClient")) {
            s->setName("AGXAccelerator");
            s->registerService();
            IOLog("manet-z7k: published chip=%x source=dt\n",MANET_DT_CHIP);
        } else s->detach(provider);
    }
    OSSafeReleaseNULL(s);
}
