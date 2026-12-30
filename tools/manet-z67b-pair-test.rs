// Stub the IOKit endpoints, exercise the exact device-pair function, and verify
// that partially opened transports are never published or leaked.
use std::sync::atomic::{AtomicUsize,Ordering::SeqCst};
static NEXT: AtomicUsize = AtomicUsize::new(2);
static BAD: AtomicUsize = AtomicUsize::new(0);
static LIVE: AtomicUsize = AtomicUsize::new(0);
const NM_V2_ERR_INVALID_ARG:i32 = -1;
const NM_V2_ERR_BACKEND:i32 = -2;
const NM_V2_OK:i32 = 0;
fn guard_ffi(f:impl FnOnce()->i32)->i32 { f() }
struct Endpoint { id:usize, extended:bool }
impl Drop for Endpoint {
    fn drop(&mut self) { LIVE.fetch_sub(1,SeqCst); }
}
impl Endpoint {
    fn open(port:u32)->Result<Self,()> {
        assert_eq!(port,37);
        let id=NEXT.fetch_add(1,SeqCst);
        if BAD.load(SeqCst)==id { return Err(()); }
        LIVE.fetch_add(1,SeqCst);
        Ok(Self {id,extended:false})
    }
}
mod backend_xnu_adreno {
    pub mod transport {
        pub mod iokit { pub(crate) use crate::Endpoint as IoKitAdrenoTransport; }
        pub trait XnuAdrenoTransport {
            fn call_tunnel(&mut self,method:u32,input:&[u8],output:&mut [u8])->Result<usize,()>;
        }
    }
}
impl backend_xnu_adreno::transport::XnuAdrenoTransport for Endpoint {
    fn call_tunnel(&mut self,m:u32,input:&[u8],out:&mut [u8])->Result<usize,()> {
        assert!(self.id==3 && !self.extended && input.is_empty() && m==0x5a180001);
        self.extended=true;
        out.copy_from_slice(&0x02000000_00800000u64.to_le_bytes());
        match BAD.load(SeqCst) {
            4=>Err(()),5=>Ok(4),6=>{out[0]=1;Ok(8)},_=>Ok(8),
        }
    }
}
struct XnuAdrenoBackend(Endpoint);
struct Info {chip_id:u32,va_start:u64,va_size:u64}
struct Params {max_bo_bytes:u64,flags:u32}
impl XnuAdrenoBackend {
    fn new(ep:Endpoint,generation:u64)->Result<Self,()> {
        assert!(generation==1 && (ep.id==3)==ep.extended);
        if BAD.load(SeqCst)==ep.id+10 { return Err(()); }
        Ok(Self(ep))
    }
    fn queue_id(&self)->u64 {
        if BAD.load(SeqCst)==self.0.id+20 {return 8;}
        self.0.id as u64
    }
    fn device_info(&self)->Info {
        let id=self.0.id;
        let fail=BAD.load(SeqCst);
        Info {chip_id:if fail==30+id {0} else {0x43051401},
              va_start:if fail==43 {0} else {0x100000000},
              va_size:if id==3 && fail!=53 {32<<20} else {2<<20}}
    }
    fn params(&self)->Params {
        let fail=BAD.load(SeqCst);
        Params {max_bo_bytes:if fail==60+self.0.id {0} else if self.0.extended {8<<20} else {262144},
                flags:if fail==73 {1} else {0x40000049}}
    }
}
pub struct NmV2Device(XnuAdrenoBackend);
fn device_create_with_backend(b:XnuAdrenoBackend)->*mut NmV2Device {
    Box::into_raw(Box::new(NmV2Device(b)))
}
#[test]
fn pair() {
    for bad in [2,3,4,5,6,12,13,22,23,32,33,43,53,62,63,73,0] {
        BAD.store(bad,SeqCst);
        NEXT.store(2,SeqCst);
        let mut d=std::ptr::dangling_mut::<NmV2Device>();
        let mut r=d;
        let status=manet_z67_pair(37,&mut d,&mut r);
        if bad!=0 {
            assert!(status!=0 && d.is_null() && r.is_null());
        } else {
            assert!(status==0 && !d.is_null() && !r.is_null() && d!=r);
            let (display,renderer)=unsafe{(Box::from_raw(d),Box::from_raw(r))};
            assert_eq!((display.0.queue_id(),renderer.0.queue_id()),(2,3));
            assert!(!display.0.0.extended && renderer.0.0.extended);
        }
        assert_eq!(LIVE.load(SeqCst),0,"case {bad}");
    }
}
