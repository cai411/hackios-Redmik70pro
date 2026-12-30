    // Extended slots use per-client reservations. Only a fixed pair of bounded
    // windows is mapped by the worker while this client's lock is held.
    bool extended18,used18;
    unsigned bytes18;
    IOReturn stage18(Buffer &b,const uint64_t *in,void *out) {
        const uint64_t va=in[1];
        if(!b.token || !b.lookups || b.va || !z18_range(va,b.bytes) ||
           in[2]!=3 || in[3]!=2)return kIOReturnBadArgument;
        for(auto &item:buffers)
            if(z18_conflict(va,b.bytes,item.va,item.bytes))return kIOReturnBadArgument;
        b.va=va;
        memcpy(out,&va,8);
        IOLog("manet-z18k: reserve=%llu va=%llx bytes=%u\n",b.handle,b.va,b.bytes);
        return kIOReturnSuccess;
    }
    IOReturn copy18(IOExternalMethodArguments *a) {
        if(!extended18 || used18 || !z11Task || current_task()!=z11Task ||
           queue!=3 || a->structureInputSize!=40 || a->structureOutputSize!=8 ||
           !a->structureOutput)return kIOReturnBadArgument;
        uint64_t q[4];
        memcpy(q,(const uint8_t *)a->structureInput+8,sizeof(q));
        if(q[0]!=queue || !q[1] || !q[2] || q[1]==q[2] || q[3]!=Z18_PAYLOAD)
            return kIOReturnBadArgument;
        uintptr_t ptr[2]={};
        for(auto &b:buffers){
            if(!b.mem || (b.handle!=q[1] && b.handle!=q[2]))continue;
            if(!b.va || !b.token || !b.lookups || b.bytes!=Z18_STORAGE)
                return kIOReturnBadArgument;
            ptr[b.handle==q[2]]=(uintptr_t)b.mem->getBytesNoCopy();
        }
        if(!ptr[0] || !ptr[1] || ptr[0]==ptr[1])return kIOReturnBadArgument;
        auto tab=IOBufferMemoryDescriptor::inTaskWithOptions(kernel_task,
            kIODirectionInOut,Z18_TABLE_BYTES,16384);
        if(!tab || !tab->getBytesNoCopy()){if(tab)tab->release();return kIOReturnNoMemory;}
        used18=true;
        const uint64_t result=manet_z18_copy((uintptr_t)tab->getBytesNoCopy(),ptr[0],ptr[1]);
        tab->release();
        IOLog("manet-z18k: copy=%llu dst=%llu bytes=%u fence=%llu\n",q[1],q[2],Z18_PAYLOAD,result);
        if(result!=7)return kIOReturnNotReady;
        memcpy(a->structureOutput,&result,8);
        return kIOReturnSuccess;
    }
