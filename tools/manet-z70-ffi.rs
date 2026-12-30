// Private service for a caller that owns four independent, idle allocations.
// The alias checks here do not replace retaining the owner at the call site.
// infos is a four-element array, out is the synchronous A2D ticket only.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn manet_z70_pair_over(
    dev: *mut NmV2Device, infos: *const NmV2ResourceInfo, out: *mut u64,
) -> i32 {
    guard_ffi(|| {
        if dev.is_null() || infos.is_null() || out.is_null() {return NM_V2_ERR_INVALID_ARG;}
        let entries=unsafe {core::slice::from_raw_parts(infos,4)};
        unsafe {*out=0;}
        let d=unsafe {&*dev};
        #[cfg(all(any(target_os="macos",target_os="ios"),not(test),not(feature="host-mock")))]
        let Ok(_fifo)=d.submit_ioctl_lock.lock() else {return NM_V2_ERR_FAULT;};
        let Ok(mut g)=d.inner.lock() else {return NM_V2_ERR_FAULT;};
        g.poll_status_page_retire();
        if !g.submitted_fences.is_empty() || g.last_submitted_fence!=g.last_completed_fence {
            return NM_V2_ERR_PLAN;
        }
        d.drain_pending_cpu_writes(&mut g);
        let mut roots=[token_from_raw(0,0,0,0);4];
        let mut views=roots;
        for (i,info) in entries.iter().enumerate(){
            let tok=token_from_raw(info.token_id,info.token_generation,info.token_kind,info.token_flags);
            let Ok(view)=g.registry.get_live(tok) else{return NM_V2_ERR_INVALID_ARG;};
            let Ok(root)=g.registry.get_live(view.root_token) else{return NM_V2_ERR_INVALID_ARG;};
            let rd=&root.descriptor;
            let need=if i==3 {2} else {1};
            let bytes=if i==0 {16384} else {3328*1792};
            if rd.token!=g.root_bo_token(tok) || roots[..i].contains(&rd.token) ||
                info.gpu_va!=rd.gpu_addr.va || info.size_bytes!=bytes ||
                info.stride_bytes!=view.descriptor.stride_bytes ||
                g.view_to_root.iter().any(|(&id,&r)|r==rd.token && id!=tok.id) {
                return NM_V2_ERR_PLAN;
            }
            for res in [view,root] {
                let desc=&res.descriptor;
                if res.active_leases!=0 || res.root_is_heap || res.aliasable ||
                    !res.last_use_fences.is_empty() || res.explicit_ubwc.is_some() ||
                    res.needs_ubwc_flag_init || desc.layout!=ImageLayout::Linear as u16 ||
                    desc.gpu_addr.va!=rd.gpu_addr.va || desc.gpu_addr.size_bytes!=bytes ||
                    (res.logical_size_bytes!=0 && res.logical_size_bytes!=bytes) ||
                    desc.visibility.gpu_access_mask & need==0 ||
                    g.tiled_sample_counts.get(&desc.token.id).copied().unwrap_or(1)!=1 {
                    return NM_V2_ERR_PLAN;
                }
                if i==0 {
                    if tok!=rd.token || tok.kind!=ResourceKind::Buffer as u16 {return NM_V2_ERR_PLAN;}
                } else if desc.pixel_format!=PixelFormat::Bgra8Unorm as u16 ||
                    (desc.width,desc.height,desc.stride_bytes)!=(828,1792,3328) {
                    return NM_V2_ERR_PLAN;
                }
            }
            roots[i]=rd.token;
            views[i]=tok;
        }
        let DeviceInner{backend,manet_stream,..}=&mut *g;
        let Ok(ticket)=backend.manet_over(manet_stream,roots[0],roots[1],roots[2],roots[3])
            else {return NM_V2_ERR_BACKEND;};
        // The board worker copies a fenced, synchronized image back into the
        // kernel alias. Subsequent consumers must see the resulting CPU writes.
        for i in [0,3] {
            let root=roots[i];
            let generation=g.root_cpu_write_gen.entry(root.id).or_insert(0);
            *generation=generation.wrapping_add(1);
            g.root_cleaned_cpu_gen.remove(&root.id);
            g.root_dirty_byte_range.insert(root.id,None);
            g.cache.mark_cpu_written(root);
            if views[i]!=root {g.cache.mark_cpu_written(views[i]);}
        }
        unsafe {*out=ticket;}
        NM_V2_OK
    })
}
