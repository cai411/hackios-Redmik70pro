
#[unsafe(no_mangle)]
pub extern "C" fn manet_z16_step(dev: *mut NmV2Device, arm: u32, out: *mut u32) -> i32 {
    guard_ffi(|| {
        if dev.is_null() || out.is_null() || arm > 1 { return NM_V2_ERR_INVALID_ARG; }
        let d = unsafe { &*dev };
        let Ok(mut g) = d.inner.lock() else { return NM_V2_ERR_FAULT; };
        if d.submitted_fence.load(Ordering::Acquire) != 0 { return NM_V2_ERR_PLAN; }
        let Ok(row) = g.backend.manet_desktop(arm == 1) else { return NM_V2_ERR_BACKEND; };
        unsafe { core::ptr::copy_nonoverlapping(row.as_ptr(),out,4); }
        NM_V2_OK
    })
}
