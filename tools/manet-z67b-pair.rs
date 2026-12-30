// Queue 1 was opened and closed by the stock capability check. Keep the
// presenter's connection free of BOs throughout its lifetime. It has no
// render commands and never contributes to the Metal device's fence counters.
#[cfg(target_os = "ios")]
#[unsafe(no_mangle)]
pub extern "C" fn manet_z67_pair(port: u32, display: *mut *mut NmV2Device,
                                  draw: *mut *mut NmV2Device) -> i32 {
    use backend_xnu_adreno::transport::{XnuAdrenoTransport, iokit::IoKitAdrenoTransport};
    guard_ffi(|| {
        if port == 0 || display.is_null() || draw.is_null() || display == draw {
            return NM_V2_ERR_INVALID_ARG;
        }
        unsafe {
            *display = core::ptr::null_mut();
            *draw = core::ptr::null_mut();
        }
        let Ok(first) = IoKitAdrenoTransport::open(port) else { return NM_V2_ERR_BACKEND; };
        let Ok(presenter) = XnuAdrenoBackend::new(first, 1) else { return NM_V2_ERR_BACKEND; };
        if presenter.queue_id()!=2 || presenter.device_info().chip_id!=0x43051401 ||
            presenter.params().max_bo_bytes!=262144 { return NM_V2_ERR_BACKEND; }
        let Ok(mut next) = IoKitAdrenoTransport::open(port) else { return NM_V2_ERR_BACKEND; };
        // Z18_OPEN must precede QUERY, GET_DEVICE_INFO and CREATE_QUEUE.
        let mut reply = [0u8; 8];
        if !matches!(next.call_tunnel(0x5a180001,&[],&mut reply),Ok(8)) ||
            u64::from_le_bytes(reply)!=((32u64<<20)<<32 | (8u64<<20)) {
            return NM_V2_ERR_BACKEND;
        }
        let Ok(renderer) = XnuAdrenoBackend::new(next, 1) else { return NM_V2_ERR_BACKEND; };
        let info = renderer.device_info();
        if renderer.queue_id()!=3 || info.chip_id!=presenter.device_info().chip_id ||
            info.va_start!=0x100000000 || info.va_size!=32<<20 ||
            renderer.params().max_bo_bytes!=8<<20 || renderer.params().flags & 0x49 !=0x49 {
            return NM_V2_ERR_BACKEND;
        }
        // No pointers escape on a failed handshake. Keep a single caller
        // responsible for destroying both objects when the backend closes.
        unsafe {
            *display = device_create_with_backend(presenter);
            *draw = device_create_with_backend(renderer);
        }
        NM_V2_OK
    })
}
