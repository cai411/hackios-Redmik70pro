// Host-only verification of the pinned NativeMetal backend's constructor and Drop.
// The transport exposes only the captured replies. No BOs or command submission.
use backend_xnu_adreno::{XnuAdrenoBackend, XnuAdrenoError, transport::XnuAdrenoTransport};
use std::{io::{self, Read}, sync::{Arc, atomic::{AtomicUsize, Ordering}}};

struct Replay {
    wire: [u8; 112], // Params, DeviceInfo, QueueReply, Status, empty CloseQueue
    calls: Arc<AtomicUsize>,
}

impl XnuAdrenoTransport for Replay {
    fn call_tunnel(&mut self, method: u32, input: &[u8], output: &mut [u8])
        -> Result<usize, XnuAdrenoError>
    {
        let step = self.calls.fetch_add(1, Ordering::SeqCst);
        let (want, request, reply): (u32, &[u8], &[u8]) = match step {
            0 => (1, &[], &self.wire[0..24]),
            1 => (15, &[], &self.wire[24..88]),
            2 => (11, &[0;8], &self.wire[88..96]),
            3 => (8, &[], &self.wire[96..112]),
            4 => (12, &self.wire[88..96], &[]),
            _ => panic!("unrecorded transaction {method}"),
        };
        assert_eq!(method, want, "unexpected backend method at step {step}");
        assert_eq!(input, request, "wrong request for method {method}");
        assert_eq!(output.len(), reply.len(), "wrong response size for method {method}");
        output.copy_from_slice(reply);
        Ok(reply.len())
    }

    fn map_cpu_view(&mut self, _: u32) -> Result<(*mut u8, usize), XnuAdrenoError> {
        panic!("unexpected map")
    }
    fn unmap_cpu_view(&mut self, _: u32, _: *mut u8) -> Result<(), XnuAdrenoError> {
        panic!("unexpected unmap")
    }
}

fn main() {
    let mut buf = Vec::new();
    io::stdin().read_to_end(&mut buf).expect("replay input");
    let wire: [u8; 112] = buf.try_into().expect("expected one complete z8 exchange");
    let calls = Arc::new(AtomicUsize::new(0));
    let transport = Replay {wire, calls: calls.clone()};
    let backend = XnuAdrenoBackend::new(transport, 1).expect("backend initialization");
    assert_eq!(calls.load(Ordering::SeqCst), 4);
    let params = backend.params();
    let dev = backend.device_info();
    let q = backend.queue_id();
    let faults = u64::from_le_bytes(wire[96..104].try_into().unwrap());
    let suspends = u64::from_le_bytes(wire[104..112].try_into().unwrap());
    assert_eq!((params.abi_version, params.input_bits, params.output_bits, params.flags,
                params.max_bo_bytes), (2, 39, 36, 0, 0));
    assert_eq!((dev.chip_id, dev.gmem_bytes, dev.gmem_base, dev.uche_trap_base),
               (0x43051401, 0x300000, 0x1000000, 0x1ffff_fffff000));
    assert_eq!((dev.va_start, dev.va_size), (0x1_00000000, 0x200000));
    assert_eq!((dev.highest_bank_bit, dev.ubwc_swizzle, dev.macrotile_mode,
                dev.ubwc_version, dev.flags, dev.reserved), (0, 0, 0, 4, 0, 0));
    assert!(q > 0 && q < u64::MAX);
    assert_eq!(faults, 0);
    assert!(!backend.status_page_active());
    assert_eq!(backend.pending_ib_count(), 0);
    drop(backend);
    assert_eq!(calls.load(Ordering::SeqCst), 5, "backend failed to close the queue");
    println!("XnuAdrenoBackend::new -> Drop OK, calls=1,15,11,8,12 chip={:#x} queue={q} faults={faults} suspends={suspends}", dev.chip_id);
}
