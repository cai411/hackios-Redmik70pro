    // The imported descriptor belongs to MiniIOSurface. Retain a separate
    // surface reference until BO retirement. Never issue a CPU map token.
    MiniIOSurface *imports20[Z18_SLOTS];
    IOReturn import20(IOExternalMethodArguments *args) {
        if(!extended18 || queue!=3 || !z11Task || current_task()!=z11Task ||
           args->structureInputSize!=24 || args->structureOutputSize!=8 ||
           !args->structureOutput)return kIOReturnBadArgument;
        uint64_t in[2];
        memcpy(in,(const uint8_t *)args->structureInput+8,sizeof(in));
        if(in[1]!=Z18_PAYLOAD || !in[0] || (in[0]&16383) ||
           bytes18>Z18_APERTURE-Z18_PAYLOAD)return kIOReturnBadArgument;
        unsigned slot=0;
        while(slot<Z18_SLOTS && buffers[slot].mem)slot++;
        if(slot==Z18_SLOTS)return kIOReturnNoResources;
        auto *surface=manet_surface20(in[0],in[1]);
        if(!surface)return kIOReturnBadArgument;
        for(auto *existing:imports20)if(existing==surface){
            MiniIOSurfaceDrop(surface);
            return kIOReturnBusy;
        }
        unsigned previous=__atomic_load_n(&z18_total,__ATOMIC_RELAXED);
        const uint64_t h=__atomic_add_fetch(&z10_ids,1,__ATOMIC_RELAXED);
        if(!h || h>0xffffffffULL || previous>Z18_APERTURE-Z18_PAYLOAD ||
           !__atomic_compare_exchange_n(&z18_total,&previous,previous+Z18_PAYLOAD,
                                        false,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){
            MiniIOSurfaceDrop(surface);
            return kIOReturnNoResources;
        }
        surface->memory->retain();
        imports20[slot]=surface;
        buffers[slot]={surface->memory,h,0,Z18_PAYLOAD,0,0};
        bytes18+=Z18_PAYLOAD;
        memcpy(args->structureOutput,&h,8);
        IOLog("manet-z20k: import=%llu sid=%u bytes=%u\n",h,surface->sid,Z18_PAYLOAD);
        return kIOReturnSuccess;
    }
