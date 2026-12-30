    // An auxiliary connection from the same task may request the one fixed copy.
    // No address, packet, length or hardware selector comes from the caller.
    task_t z11Task;
    void z11Offer() {
        if(!z11Lock || !z11Task || queue!=2 || !buffers[0].va || !buffers[1].va)return;
        IOLockLock(z11Lock);
        if(!z11Owner){retain();z11Owner=this;}
        IOLockUnlock(z11Lock);
    }
    void z11Forget() {
        if(!z11Lock)return;
        IOLockLock(z11Lock);
        bool mine=z11Owner==this;
        if(mine)z11Owner=nullptr;
        IOLockUnlock(z11Lock);
        if(mine)release();
    }
    IOReturn z11Request() {
        if(!z11Lock || !z11Task || queue || z11Task!=current_task())return kIOReturnNotReady;
        IOLockLock(z11Lock);
        ManetInfoClient *owner=z11Owner;
        if(!owner || owner==this || owner->z11Task!=z11Task)owner=nullptr;
        else z11Owner=nullptr; // transfer the retained reference, never nest the registry lock
        IOLockUnlock(z11Lock);
        if(!owner)return kIOReturnNotReady;
        if(!IOLockTryLock(owner->guard)){owner->release();return kIOReturnNotReady;}
        IOReturn rc=owner->z11Run();
        IOLockUnlock(owner->guard);
        owner->release();
        return rc;
    }
    IOReturn z11Run() {
        if(queue!=2 || !tables || buffers[2].mem || buffers[3].mem)return kIOReturnNotReady;
        auto p=(uint64_t *)tables->getBytesNoCopy();
        for(unsigned i=0;i<2;i++){
            auto &b=buffers[i];
            if(!b.mem || b.bytes!=131072 || !b.token || b.lookups!=1 ||
               b.handle!=i+1 || b.va!=baseVA+0x1e0000-i*0x20000)return kIOReturnBadArgument;
            for(unsigned j=0;j<32;j++){
                uint64_t pa=physical(b.mem,j*4096);
                if(!pa || p[1024+480-32*i+j]!=(pa|0xe03ULL|(3ULL<<53)))return kIOReturnBadArgument;
            }
        }
        // guard prevents close, free and descriptor lookup through the entire rendezvous.
        unsigned result=manet_z11_copy((uintptr_t)p,(uintptr_t)buffers[0].mem->getBytesNoCopy(),
                                       (uintptr_t)buffers[1].mem->getBytesNoCopy());
        IOLog("manet-z11k: fixed_copy=%u\n",result);
        return result==1?kIOReturnSuccess:kIOReturnNotReady;
    }
