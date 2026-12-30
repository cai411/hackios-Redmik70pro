        // The diagnostic bundle supports exactly one aligned buffer blit.
        let Some((src,dst)) = taken_plan.manet_blit() else { return NM_V2_ERR_PLAN; };
        if !import_seeds.is_empty() { return NM_V2_ERR_INVALID_ARG; }
        let Ok(mut g) = d.inner.lock() else { return NM_V2_ERR_FAULT; };
        if d.submitted_fence.load(Ordering::Acquire) != 0 { return NM_V2_ERR_PLAN; }
        let Ok(value) = g.backend.manet_copy(src,dst) else { return NM_V2_ERR_BACKEND; };
        d.submitted_fence.store(value,Ordering::Release);
        d.retired_fence.store(value,Ordering::Release);
        MANET_RECEIPT.store(value,Ordering::Release);
        unsafe { *out_fence_value = value; }
        NM_V2_OK
    })
}

static MANET_RECEIPT: AtomicU64 = AtomicU64::new(0);
#[unsafe(no_mangle)]
pub extern "C" fn manet_z13_receipt() -> u64 {
    MANET_RECEIPT.load(Ordering::Acquire)
}
