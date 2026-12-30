        // The diagnostic bundle supports exactly one fixed A750 render pass.
        let Some(view) = taken_plan.manet_pass() else { return NM_V2_ERR_PLAN; };
        if !import_seeds.is_empty() { return NM_V2_ERR_INVALID_ARG; }
        let Ok(mut g) = d.inner.lock() else { return NM_V2_ERR_FAULT; };
        if d.submitted_fence.load(Ordering::Acquire) != 0 { return NM_V2_ERR_PLAN; }
        let Some(dst) = g.view_to_root.get(&view.id).copied() else { return NM_V2_ERR_PLAN; };
        let Ok(value) = g.backend.manet_render(dst) else { return NM_V2_ERR_BACKEND; };
        d.submitted_fence.store(value,Ordering::Release);
        d.retired_fence.store(value,Ordering::Release);
        MANET_RECEIPT.store(value,Ordering::Release);
        unsafe { *out_fence_value = value; }
        NM_V2_OK
    })
}

static MANET_RECEIPT: AtomicU64 = AtomicU64::new(0);
#[unsafe(no_mangle)]
pub extern "C" fn manet_z14_receipt() -> u64 {
    MANET_RECEIPT.load(Ordering::Acquire)
}
