    // Called under the per-connection lock. All resource references remain
    // valid until the synchronous worker copies the retired output back.
    uint64_t sequence69,fence69;
    IOReturn texture69(IOExternalMethodArguments *a) {
        using namespace manet69;
        if(!extended18 || used18 || queue!=3 || !z11Task || current_task()!=z11Task ||
           !manet_z16_reader() || !a || !a->structureInput ||
           a->structureInputSize!=8+sizeof(Flex) || !a->structureOutput ||
           a->structureOutputSize!=8)return kIOReturnBadArgument;
        Flex f;
        memcpy(&f,(const uint8_t *)a->structureInput+8,sizeof(f));
        if(!valid(f,sequence69))return kIOReturnBadArgument;
        Buffer *b[4]={};
        uint8_t *p[4]={};
        for(unsigned k=0;k<4;k++){
            unsigned i=0;
            for(;i<Z18_SLOTS;i++)if(buffers[i].handle==f.access[k].handle)break;
            if(i==Z18_SLOTS)return kIOReturnBadArgument;
            Buffer &buf=buffers[i];
            b[k]=&buf;
            if(!usable69(buf,k==3) || !z18_range(buf.va,buf.bytes) ||
               buf.bytes!=(k?Bytes:16384u) || (!k && buf.va!=f.iova))
                return kIOReturnBadArgument;
            for(unsigned j=0;j<k;j++){
                if(b[j]->mem==buf.mem || z18_conflict(buf.va,buf.bytes,b[j]->va,b[j]->bytes))
                    return kIOReturnBadArgument;
            }
            auto *s=imports20[i];
            if(s){
                const auto &v=s->info;
                if(!k || s->client || s->clientReadOnly || s->memory!=buf.mem || !s->kbase ||
                   s->kpixels!=s->kbase+16384 || v.protectionOptions || v.planeCount ||
                   v.elementWidth!=1 || v.elementHeight!=1 || v.sliceCount>1 || v.subsampling ||
                   v.bytesPerElement!=4 || v.offset || v.bytesPerRow!=Pitch || v.allocSize!=Bytes ||
                   v.width!=Width || v.height!=Height || v.pixelFormat!=BGRA ||
                   buf.mem->getLength()<16384+Bytes)return kIOReturnBadArgument;
                p[k]=(uint8_t *)s->kpixels;
            }else{
                if(buf.mem->getLength()<buf.bytes)return kIOReturnBadArgument;
                p[k]=(uint8_t *)buf.mem->getBytesNoCopy();
            }
            if(!p[k] || ((uintptr_t)p[k]&3))return kIOReturnBadArgument;
            for(unsigned j=0;j<k;j++)
                if(z18_conflict((uintptr_t)p[k],buf.bytes,(uintptr_t)p[j],b[j]->bytes))
                    return kIOReturnBadArgument;
        }
        Over op;
        memcpy(&op,p[0],sizeof(op));
        if(!descriptor(f,op))return kIOReturnBadArgument;
        unsigned done=manet_over69(p[1],p[2],p[3]);
        if(done<=0x5300u || done>0x5360u || done<=fence69)return kIOReturnNotReady;
        sequence69=f.sequence;
        fence69=done;
        memcpy(a->structureOutput,&fence69,8);
        if(sequence69<=2 || !(sequence69%16))
            IOLog("manet-z69: texture seq=%llu fence=%u\n",sequence69,done);
        return kIOReturnSuccess;
    }
    IOReturn wait69(IOExternalMethodArguments *a) {
        if(!extended18 || used18 || !z11Task || z11Task!=current_task() || queue!=3 ||
           !a || !a->structureInput || a->structureInputSize!=24 || a->structureOutputSize ||
           !fence69)return kIOReturnBadArgument;
        uint64_t value;
        memcpy(&value,(const uint8_t *)a->structureInput+8,8);
        return value==fence69?kIOReturnSuccess:kIOReturnBadArgument;
    }
