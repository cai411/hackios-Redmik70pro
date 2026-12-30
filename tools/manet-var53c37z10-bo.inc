    // Only the test client can see these descriptors. No DMA publication or submission.
    struct Buffer {
        IOBufferMemoryDescriptor *mem;
        uint64_t handle,va;
        uint32_t bytes,token,lookups;
    } buffers[4];
    IOBufferMemoryDescriptor *tables;
    IOLock *guard;
    static constexpr uint64_t baseVA=0x100000000ULL;
    static constexpr uint32_t limit=262144;
    static uint64_t physical(IOBufferMemoryDescriptor *mem, unsigned offset) {
        IOByteCount span=0;
        uint64_t pa=mem->getPhysicalSegment(offset,&span,kIOMemoryMapperNone);
        return (span>=4096 && !(pa&4095) && !(pa>>36)) ? pa:0;
    }
    bool ensureTables() {
        if(tables)return true;
        auto m=IOBufferMemoryDescriptor::inTaskWithOptions(kernel_task,kIODirectionInOut,16384,16384);
        if(!m)return false;
        auto p=(uint64_t *)m->getBytesNoCopy();
        uint64_t pa=physical(m,0);
        if(!p || !pa || (pa&16383) || physical(m,4096)!=pa+4096 || physical(m,8192)!=pa+8192){
            m->release();return false;
        }
        memset(p,0,16384);
        p[4]=(pa+4096)|3; // 4 GiB, 39-bit VA, 4 KiB translation granule
        p[512]=(pa+8192)|3;
        tables=m;
        return true;
    }
    uint64_t *leaves() {return (uint64_t *)tables->getBytesNoCopy()+1024;}
    IOReturn stage(Buffer &b,const uint64_t *in,void *out) {
        uint64_t va=in[1];
        if(!b.token || !b.lookups || b.va || va<baseVA || (va&4095) ||
           va-baseVA>0x200000-b.bytes || in[2]!=3 || in[3]!=2)return kIOReturnBadArgument;
        uint64_t *p=leaves()+((va-baseVA)>>12);
        unsigned pages=b.bytes>>12;
        for(unsigned j=0;j<pages;j++)if(p[j])return kIOReturnBadArgument;
        for(unsigned j=0;j<pages;j++){
            uint64_t pa=physical(b.mem,j<<12);
            if(!pa){
                memset(p,0,j*8);
                return kIOReturnNotReady;
            }
            p[j]=pa|0xe03ULL|(3ULL<<53);
        }
        b.va=va;
        memcpy(out,&va,8);
        IOLog("manet-z10k: stage=%llu va=%llx pages=%u published=0\n",b.handle,va,pages);
        return kIOReturnSuccess;
    }
    void retire(Buffer &b,unsigned automatic) {
        if(b.va)memset(leaves()+((b.va-baseVA)>>12),0,(b.bytes>>12)*8);
        uint64_t h=b.handle;
        uint32_t refs=b.mem->getRetainCount();
        b.mem->release(); // IOKit maps retain their backing until actual unmap
        b={};
        unsigned live=0;
        for(auto &item:buffers)if(item.mem)++live;
        if(!live && tables){
            unsigned left=0;
            for(unsigned i=0;i<512;i++)if(leaves()[i])++left;
            tables->release();
            tables=nullptr;
            IOLog("manet-z10k: tables_released=1 remaining=%u\n",left);
        }
        __atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);
        IOLog("manet-z10k: free=%llu auto=%u live=%u refs=%u\n",h,automatic,live,refs);
    }
    void cleanup() {
        for(auto &b:buffers)if(b.mem)retire(b,1);
    }
    IOReturn allocate(const uint64_t *in,void *out) {
        if(!queue || !in[0] || in[0]>limit || (in[0]&4095) || in[1]<12 || in[1]>14)
            return kIOReturnBadArgument;
        Buffer *slot=nullptr;
        for(auto &b:buffers)if(!b.mem){slot=&b;break;}
        if(!slot)return kIOReturnNoResources;
        if(__atomic_add_fetch(&z10_active,1,__ATOMIC_RELAXED)>8){
            __atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);
            return kIOReturnNoResources;
        }
        uint32_t bytes=(uint32_t)in[0],span=(bytes+16383)&~16383u;
        auto m=IOBufferMemoryDescriptor::inTaskWithOptions(kernel_task,
            kIODirectionInOut|kIOMemoryKernelUserShared,span,16384);
        uint64_t handle=__atomic_add_fetch(&z10_ids,1,__ATOMIC_RELAXED);
        if(!m || !m->getBytesNoCopy() || !handle || !ensureTables()){
            if(m)m->release();
            __atomic_sub_fetch(&z10_active,1,__ATOMIC_RELAXED);
            return kIOReturnNoMemory;
        }
        memset(m->getBytesNoCopy(),0,span);
        *slot={m,handle,0,bytes,0,0};
        memcpy(out,&handle,8);
        IOLog("manet-z10k: alloc=%llu bytes=%u span=%u\n",handle,bytes,span);
        return kIOReturnSuccess;
    }
    IOReturn memoryOp(uint32_t method,const uint64_t *in,void *out) {
        if(method==2)return allocate(in,out);
        for(auto &b:buffers)if(b.mem && in[0]==b.handle){
            if(method==3 && queue)return stage(b,in,out);
            if(method==4 && !b.token){retire(b,0);return kIOReturnSuccess;}
            if(method==13 && queue && !b.token){
                uint64_t id=__atomic_add_fetch(&z10_tokens,1,__ATOMIC_RELAXED);
                if(id>=0x10000000)return kIOReturnNoResources;
                b.token=0x51000000u+(uint32_t)id;
                b.lookups=0;
                uint64_t reply[2]={b.token,b.bytes};
                memcpy(out,reply,16);
                return kIOReturnSuccess;
            }
            if(method==14 && b.token && in[1]==b.token){
                // Digest the kernel alias of the diagnostic pattern, never log contents.
                const volatile uint32_t *p=(const volatile uint32_t *)b.mem->getBytesNoCopy();
                uint32_t sum=2166136261u;
                for(unsigned j=0;j<b.bytes/4;j++)sum=(sum^p[j])*16777619u;
                IOLog("manet-z10k: unmap=%llu lookups=%u hash=%08x\n",b.handle,b.lookups,sum);
                b.token=0;
                return kIOReturnSuccess;
            }
        }
        return kIOReturnBadArgument;
    }
public:
    IOReturn clientMemoryForType(UInt32 type,IOOptionBits *options,IOMemoryDescriptor **memory) override {
        if(!options || !memory || !guard)return kIOReturnBadArgument;
        *memory=nullptr;
        IOReturn rc=kIOReturnBadArgument;
        IOLockLock(guard);
        if(type && queue!=~0ULL)for(auto &b:buffers)if(b.mem && type==b.token){
            b.mem->retain();
            *memory=b.mem;
            *options=0;
            ++b.lookups;
            rc=kIOReturnSuccess;
            break;
        }
        IOLockUnlock(guard);
        return rc;
    }
    void free() override {
        if(guard){
            cleanup();
            IOLockFree(guard);
            guard=nullptr;
        }
        IOUserClient::free();
    }
