    // Synchronous only. The client's existing guard covers import and retirement.
    IOReturn paint20(IOExternalMethodArguments *args) {
        static_assert(sizeof(z20_request)==48,"z20 paint ABI");
        if(!extended18 || !used18 || !z11Task || current_task()!=z11Task ||
           queue!=3 || args->structureInputSize!=8+sizeof(z20_request) ||
           args->structureOutputSize!=8 || !args->structureOutput)return kIOReturnBadArgument;
        z20_request request;
        memcpy(&request,(const uint8_t*)args->structureInput+8,sizeof(request));
        if(request.queue!=queue || !request.sid || !z20_valid(&request.scene))
            return kIOReturnBadArgument;
        for(unsigned i=0;i<Z18_SLOTS;i++){
            auto *s=imports20[i];
            if(!s || s->sid!=request.sid)continue;
            auto &b=buffers[i];
            if(!s->memory || s->memory!=b.mem || !s->kpixels ||
               s->kpixels!=s->kbase+16384 || s->info.protectionOptions ||
               s->info.elementWidth!=1 || s->info.elementHeight!=1 ||
               s->info.sliceCount>1 || s->info.subsampling || s->info.offset ||
               s->info.planeCount || s->info.bytesPerRow!=3328 ||
               s->info.pixelFormat!=0x42475241u || s->info.width!=828 ||
               s->info.height!=1792 || s->info.allocSize!=Z18_PAYLOAD ||
               s->memory->getLength()<16384+Z18_PAYLOAD || b.token || b.lookups ||
               b.bytes!=Z18_PAYLOAD || !z18_range(b.va,b.bytes))return kIOReturnBadArgument;
            auto tab=IOBufferMemoryDescriptor::inTaskWithOptions(kernel_task,
                kIODirectionInOut,Z18_TABLE_BYTES,16384);
            if(!tab || !tab->getBytesNoCopy()){if(tab)tab->release();return kIOReturnNoMemory;}
            const uint64_t fence=manet_z20_paint((uintptr_t)tab->getBytesNoCopy(),
                (uintptr_t)s->kpixels,&request.scene);
            tab->release();
            IOLog("manet-z20k: paint=%llu sid=%u layers=%u fence=%llu\n",
                b.handle,request.sid,request.scene.count,fence);
            if(fence!=8)return kIOReturnNotReady;
            memcpy(args->structureOutput,&fence,8);
            return kIOReturnSuccess;
        }
        return kIOReturnBadArgument;
    }
