    uint32_t access69[Z18_SLOTS];
    IOReturn stage18(Buffer &b,const uint64_t *in,void *out) {
        const unsigned index=(unsigned)(&b-buffers);
        uint32_t access=0;
        if(!b.mem || index>=Z18_SLOTS || !out || !extended18 || !z11Task ||
           current_task()!=z11Task || access69[index] ||
           !manet69::reserve(queue,b.handle,b.bytes,b.va,imports20[index]!=nullptr,
                             b.token,b.lookups,in,access))return kIOReturnBadArgument;
        for(const auto &item:buffers)
            if(z18_conflict(in[1],b.bytes,item.va,item.bytes))return kIOReturnBadArgument;
        b.va=in[1];
        access69[index]=access;
        memcpy(out,&b.va,8);
        return kIOReturnSuccess;
    }
    bool usable69(const Buffer &b,bool write) const {
        const unsigned i=(unsigned)(&b-buffers);
        return i<Z18_SLOTS && b.mem && b.va && manet69::usable(access69[i],write,
               imports20[i]!=nullptr,b.token,b.lookups);
    }
