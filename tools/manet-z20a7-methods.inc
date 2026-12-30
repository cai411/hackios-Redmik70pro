    // Queue 3: synchronous validated solid layer IB. No client PM4 is executed.
    uint64_t retired27;
    IOReturn method27(unsigned method, IOExternalMethodArguments *a) {
        if(!extended18 || !used18 || !z11Task || current_task()!=z11Task || queue!=3)
            return kIOReturnNotReady;
        const uint8_t *in=(const uint8_t *)a->structureInput+8;
        if(method==6){
            if(a->structureInputSize!=24 || a->structureOutputSize)return kIOReturnBadArgument;
            uint64_t wait[2];
            memcpy(wait,in,sizeof(wait));
            // The client guard serializes wait with the full synchronous draw.
            if(!retired27 || wait[0]!=retired27)return kIOReturnBadArgument;
            IOLog("manet-z27k: method=6 queue=3 fence=%llu timeout=%llu retired=1\n",wait[0],wait[1]);
            return kIOReturnSuccess;
        }
        if(method!=21 || a->structureInputSize!=8+sizeof(Z12Flex) ||
           a->structureOutputSize!=8 || !a->structureOutput || retired27)return kIOReturnBadArgument;
        Z12Flex f;
        memcpy(&f,in,sizeof(f));
        if(f.count!=1 || f.accesses!=2 || f.flags!=7 || f.reserved || f.id!=queue ||
           f.dependency || f.timeout || f.sequence!=1 || !f.ib || f.bytes!=sizeof(z20_request) ||
           f.access[0].handle!=f.ib || f.access[0].offset || f.access[0].mode!=0x40000001u ||
           !f.access[1].handle || f.access[1].handle==f.ib || f.access[1].offset ||
           f.access[1].mode!=(0x80000000u|Z18_PAYLOAD/4096) ||
           f.access[0].tag || f.access[1].tag)return kIOReturnBadArgument;
        z20_request request={};
        bool copied=false;
        for(unsigned i=0;i<Z18_SLOTS;i++){
            auto &b=buffers[i];
            if(!b.mem || b.handle!=f.ib)continue;
            if(imports20[i] || !b.token || b.lookups!=1 || b.bytes!=16384 ||
               b.va!=f.iova || !z18_range(b.va,b.bytes) || b.mem->getLength()<b.bytes ||
               !b.mem->getBytesNoCopy())return kIOReturnBadArgument;
            memcpy(&request,b.mem->getBytesNoCopy(),sizeof(request));
            copied=true;
            break;
        }
        if(!copied || request.queue!=queue || !request.sid || !z20_valid(&request.scene))
            return kIOReturnBadArgument;
        IOLog("manet-z27k: method=21 queue=3 ib=%llu dst=%llu sid=%u layers=%u\n",
            f.ib,f.access[1].handle,request.sid,request.scene.count);
        return paint27(a,request,f.access[1].handle);
    }
