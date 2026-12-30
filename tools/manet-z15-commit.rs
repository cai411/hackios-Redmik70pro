        // This queue accepts exactly two ordered passes.
        if !import_seeds.is_empty() { return NM_V2_ERR_INVALID_ARG; }
        let Ok(mut g) = d.inner.lock() else { return NM_V2_ERR_FAULT; };
        let prior = d.submitted_fence.load(Ordering::Acquire);
        if d.retired_fence.load(Ordering::Acquire) != prior ||
           MANET_RECEIPT.load(Ordering::Acquire) != prior { return NM_V2_ERR_PLAN; }
        let sequence = match prior { 0 => 1, 5 => 2, _ => return NM_V2_ERR_PLAN };
        let Some(view) = taken_plan.manet_pass(sequence) else { return NM_V2_ERR_PLAN; };
        let Some(dst) = g.view_to_root.get(&view.id).copied() else { return NM_V2_ERR_PLAN; };
        let Ok(value) = g.backend.manet_render(dst, sequence) else { return NM_V2_ERR_BACKEND; };
        d.submitted_fence.store(value,Ordering::Release);
        d.retired_fence.store(value,Ordering::Release);
        MANET_RECEIPT.store(value,Ordering::Release);
        unsafe { *out_fence_value = value; }
        NM_V2_OK
    })
}

static MANET_RECEIPT: AtomicU64 = AtomicU64::new(0);
#[unsafe(no_mangle)]
pub extern "C" fn manet_z15_receipt() -> u64 {
    MANET_RECEIPT.load(Ordering::Acquire)
}
