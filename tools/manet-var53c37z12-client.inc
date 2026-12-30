    // ABI v2, tunnel selector zero. Only one IB and two page intervals.
    struct Z12Flex {
        uint32_t count,accesses,flags,reserved;
        uint64_t id,dependency,timeout,sequence;
        uint64_t ib,iova,bytes;
        struct Access { uint64_t handle; uint32_t offset,mode; uint64_t tag; } access[2];
    };
    static_assert(sizeof(Z12Flex)==120,"Method 21 layout");
    uint64_t z12Retired;
    bool z12Used;

    IOReturn z12Method(unsigned method,IOExternalMethodArguments *a) {
        if(!z11Task || z11Task!=current_task())return kIOReturnNotReady;
        auto data=(const uint8_t *)a->structureInput+8;
        if(method==6){
            if(a->structureInputSize!=24 || a->structureOutputSize)return kIOReturnBadArgument;
            uint64_t wait[2];
            memcpy(wait,data,sizeof(wait));
            // Submit is synchronous. No outstanding job can require a sleep.
            if(!z12Retired || wait[0]!=z12Retired)return kIOReturnBadArgument;
            IOLog("manet-z12k: wait=%llu timeout=%llu retired=1\n",wait[0],wait[1]);
            return kIOReturnSuccess;
        }
        if(a->structureInputSize!=128 || a->structureOutputSize!=8 || !a->structureOutput)
            return kIOReturnBadArgument;
        Z12Flex f;
        memcpy(&f,data,sizeof(f));
        if(f.count!=1 || f.accesses!=2 || f.flags!=7 || f.reserved || f.id!=2 ||
           f.dependency || f.timeout || f.sequence!=1 || f.ib!=3 || f.bytes!=576 ||
           f.access[0].handle!=1 || f.access[0].offset!=4 || f.access[0].mode!=0x40000018 ||
           f.access[1].handle!=2 || f.access[1].offset!=4 || f.access[1].mode!=0x80000018 ||
           f.access[0].tag || f.access[1].tag)return kIOReturnBadArgument;
        if(z12Retired)return kIOReturnNotReady;
        uint64_t fence=0;
        IOReturn rc;
        if(queue==f.id)rc=z12Submit(f,&fence);
        else {
            // The private probe uses the z11 same-task auxiliary channel.
            if(queue || !z11Lock)return kIOReturnNotReady;
            IOLockLock(z11Lock);
            ManetInfoClient *owner=z11Owner;
            if(owner && owner!=this && owner->z11Task==z11Task)owner->retain();
            else owner=nullptr;
            IOLockUnlock(z11Lock);
            if(!owner)return kIOReturnNotReady;
            rc=kIOReturnNotReady;
            if(IOLockTryLock(owner->guard)){
                rc=owner->z12Submit(f,&fence);
                IOLockUnlock(owner->guard);
            }
            owner->release();
        }
        if(rc)return rc;
        z12Retired=fence;
        memcpy(a->structureOutput,&fence,8);
        IOLog("manet-z12k: reply=%llu bytes=8\n",fence);
        return kIOReturnSuccess;
    }
    IOReturn z12Submit(const Z12Flex &f,uint64_t *reply) {
        if(queue!=f.id || z12Used || !tables || buffers[3].mem)return kIOReturnNotReady;
        auto &ib=buffers[2];
        if(!ib.mem || !ib.token || ib.lookups!=1 || ib.bytes!=16384 || ib.handle!=f.ib ||
           !ib.va || ib.va!=f.iova || ib.va<baseVA || ib.va>baseVA+0x1bc000 || (ib.va&4095))
            return kIOReturnBadArgument;
        uint64_t *leaf=leaves()+((ib.va-baseVA)>>12);
        for(unsigned i=0;i<4;i++){
            uint64_t pa=physical(ib.mem,4096*i);
            if(!pa || leaf[i]!=(pa|0xe03ULL|(3ULL<<53)))return kIOReturnBadArgument;
        }
        // Copy once. The caller can still write its BO, never this snapshot.
        uint32_t packets[144];
        memcpy(packets,ib.mem->getBytesNoCopy(),sizeof(packets));
        for(unsigned i=0;i<24;i++){
            const uint32_t *q=packets+6*i;
            if(q[0]!=0x70758005u || q[1]!=1024 || q[2]!=0x1e4000+4096*i ||
               q[3]!=1 || q[4]!=0x1c4000+4096*i || q[5]!=1)return kIOReturnBadArgument;
        }
        z12Used=true;
        memset(leaf,0,32); // CPU-only IB, z11_validate requires every other PTE empty
        IOLog("manet-z12k: method=21 queue=2 seq=1 ib=3 bytes=576 accesses=2 snapshot=1\n");
        return z11Run(packets,reply);
    }
