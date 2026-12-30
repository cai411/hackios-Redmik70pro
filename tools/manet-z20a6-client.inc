    // Caller holds the client's guard. Keep descriptors and surface references
    // pinned until the consumer has finished with this plan. No GPU dispatch.
    bool resolve26(IOExternalMethodArguments *args, uint64_t previous,
                   manet26::Plan &plan, unsigned (&indices)[Z18_SLOTS]) {
        plan={};
        if (!args || !extended18 || !z11Task || current_task()!=z11Task ||
            queue!=3 || !args->structureInput || args->structureOutputSize!=8 ||
            !args->structureOutput) return false;
        manet26::Slot slots[Z18_SLOTS];
        unsigned count=0;
        for (unsigned i=0;i<Z18_SLOTS;i++) {
            auto &b=buffers[i];
            if (!b.mem || !b.va) continue;
            auto *surface=imports20[i];
            if (surface) {
                if (b.mem!=surface->memory || !surface->kbase ||
                    surface->kpixels!=surface->kbase+16384 || b.token || b.lookups ||
                    surface->client || surface->clientReadOnly || surface->info.offset ||
                    surface->info.planeCount || surface->info.allocSize!=b.bytes ||
                    surface->info.bytesPerRow!=3328 || surface->info.height!=1792 ||
                    surface->info.width!=828 || surface->info.bytesPerElement!=4 ||
                    surface->info.pixelFormat!=0x42475241u) return false;
            } else if (!b.token || !b.lookups) return false;
            indices[count]=i;
            slots[count++]={b.handle,b.va,b.bytes,b.mem->getLength(),surface!=nullptr};
        }
        return manet26::resolve(args->structureInput,args->structureInputSize,
                                slots,count,previous,plan);
    }
