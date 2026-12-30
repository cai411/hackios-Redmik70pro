#[cfg(test)]
mod manet_over_test {
    use super::*;
    use crate::transport::MockXnuTransport;
    use native_metal_schema::{ImageLayout, ResourceKind, PixelFormat};

    #[derive(Clone,Copy,Default,PartialEq)]
    enum Fault { #[default] None, Low, High, Stale, Truncated, FailWait, ExtraWait }

    // Keep upstream tests and MockXnuTransport defaults unchanged. The wrapper
    // alters only the test device profile and lets the stock mock decode every
    // resource map, submit and wait before recording a successful transaction.
    #[derive(Default)]
    struct Fixture {
        mock: MockXnuTransport,
        wire: Vec<u8>,
        fault: Fault,
    }
    impl XnuAdrenoTransport for Fixture {
        fn map_cpu_view(&mut self,id:u32)->Result<(*mut u8,usize),XnuAdrenoError> {
            self.mock.map_cpu_view(id)
        }
        fn unmap_cpu_view(&mut self,id:u32,ptr:*mut u8)->Result<(),XnuAdrenoError> {
            self.mock.unmap_cpu_view(id,ptr)
        }
        fn call_tunnel(&mut self,id:u32,input:&[u8],output:&mut[u8])->Result<usize,XnuAdrenoError> {
            let n=self.mock.call_tunnel(id,input,output)?;
            match id {
                method::GET_DEVICE_INFO => output[..4].copy_from_slice(&0x43051401u32.to_le_bytes()),
                method::QUERY => output[16..24].copy_from_slice(&(8u64<<20).to_le_bytes()),
                method::SUBMIT_MANIFEST_FLEX | method::WAIT_FENCE | method::BO_MAP => {
                    self.wire.extend_from_slice(&crate::abi::NATIVE_ADRENO_TUNNEL_MAGIC.to_le_bytes());
                    self.wire.extend_from_slice(&id.to_le_bytes());
                    self.wire.extend_from_slice(input);
                    match (id,self.fault) {
                        (21,Fault::Low)=>output.copy_from_slice(&0x5300u64.to_le_bytes()),
                        (21,Fault::High)=>output.copy_from_slice(&0x5361u64.to_le_bytes()),
                        (21,Fault::Stale)=>output.copy_from_slice(&0x5301u64.to_le_bytes()),
                        (21,Fault::Truncated)=>return Ok(7),
                        (6,Fault::FailWait)=>return Err(XnuAdrenoError::InvalidBoHandle),
                        (6,Fault::ExtraWait)=>return Ok(1),
                        _=>(),
                    }
                }
                _=>(),
            }
            Ok(n)
        }
    }
    type Backend=XnuAdrenoBackend<Fixture>;
    const SIZE: usize=3328*1792;
    fn setup(imports:Option<usize>)->(Backend,[NmResourceToken;4]) {
        let mut io=MockXnuTransport::default();
        io.params_flags=0x40000049;
        io.va_size_override=Some(32<<20);
        io.start_manet_fixture();
        let mut b=XnuAdrenoBackend::new(Fixture{mock:io,..Fixture::default()},1).unwrap();
        let mut req=ResourceAllocRequest{
            kind:ResourceKind::Buffer as u16,size_bytes:16384,align_bytes:16384,
            layout:ImageLayout::Linear as u16,pixel_format:PixelFormat::None as u16,
            width:16384,height:1,stride_bytes:16384,
            visibility:NmVisibilityContract{coherency_mode:0,cpu_access_mask:3,
                gpu_access_mask:3,capability_flags:0},
            external_handle:None,
        };
        let cmd=b.allocate_or_import(&req).unwrap().token;
        req.kind=ResourceKind::Texture2D as u16;
        req.size_bytes=3328*1792;
        req.width=828;
        req.height=1792;
        req.stride_bytes=3328;
        req.pixel_format=PixelFormat::Bgra8Unorm as u16;
        let mut roots=[cmd;4];
        for i in 1..4 {
            if let Some(address)=imports {
                req.kind=ResourceKind::ExternalIoSurface as u16;
                req.external_handle=Some((address+(i-1)*SIZE) as u64);
                req.visibility.gpu_access_mask=if i==3 {3} else {1};
            }
            roots[i]=b.allocate_or_import(&req).unwrap().token;
        }
        (b,roots)
    }
    fn write_trace(name:&str,b:&Backend){
        let dir=std::path::PathBuf::from(std::env::var_os("MANET_TRACE_DIR").unwrap());
        let payload=&b.transport().wire;
        assert_eq!(payload.len(),4*40+2*(176+24+56));
        std::fs::write(dir.join(name),payload).unwrap();
    }
    #[test]
    fn live_roots_and_receipts() {
        let (mut b,[cmd,src,bg,dst])=setup(None);
        let mut stream=ManetOverStream::default();
        let mut stale=src;stale.generation+=1;
        assert!(b.manet_over(&mut stream,cmd,stale,bg,dst).is_err());
        assert!(b.manet_over(&mut stream,cmd,src,bg,bg).is_err());
        let old=b.bos[&src.id].descriptor;
        b.bos.get_mut(&src.id).unwrap().descriptor.stride_bytes=3312;
        assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
        b.bos.get_mut(&src.id).unwrap().descriptor=old;
        b.bos.get_mut(&src.id).unwrap().as_generation+=1;
        assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
        b.bos.get_mut(&src.id).unwrap().as_generation-=1;
        let caps=b.bos[&dst.id].descriptor;
        b.bos.get_mut(&dst.id).unwrap().descriptor.visibility.gpu_access_mask=1;
        assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
        b.bos.get_mut(&dst.id).unwrap().descriptor=caps;
        assert_eq!(b.transport().mock.manifest_flex_attempts,0);
        for n in 1..=2u64 {
            let f=b.manet_over(&mut stream,cmd,src,bg,dst).unwrap();
            assert_eq!(f,0x5300+n);
            assert_eq!(stream.seq,n);
            let bytes=b.read_bo(cmd,0,56).unwrap();
            b.transport_mut().wire.extend_from_slice(&bytes);
            assert_eq!(&bytes[..4],&0x69324642u32.to_le_bytes());
            assert_eq!(&bytes[24..32],&n.to_le_bytes());
            for (i,t) in [cmd,src,bg,dst].iter().enumerate() {
                let h=b.bos[&t.id].handle;
                if i>0 {assert_eq!(&bytes[24+i*8..32+i*8],&h.to_le_bytes());}
                let bits=[0x40000001u32,0x400005b0,0x400005b0,0x800005b0][i];
                assert_eq!(b.transport().mock.last_manifest_accesses[i],(h,0,bits,0));
            }
        }
        write_trace("owned.bin",&b);
        assert_eq!(b.transport().mock.wait_fence_calls,2);
        b.transport_mut().mock.reject_manifest_flex=true;
        assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
        b.transport_mut().mock.reject_manifest_flex=false;
        assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
        assert!(stream.uncertain);
        assert_eq!(b.transport().mock.manifest_flex_attempts,3);
        assert_eq!(b.transport().mock.wait_fence_calls,2);
        for t in [dst,bg,src,cmd]{b.free_bo(t).unwrap();}
    }

    #[test]
    fn imports_and_alias_checks(){
        let mut storage=vec![0u8;3*SIZE+16384];
        let address=(storage.as_mut_ptr() as usize+16383)&!16383;
        let (mut b,[cmd,src,bg,dst])=setup(Some(address));
        let mut stream=ManetOverStream::default();
        let original=b.bos[&bg.id].cpu_ptr;
        b.bos.get_mut(&bg.id).unwrap().cpu_ptr=b.bos[&src.id].cpu_ptr;
        assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
        b.bos.get_mut(&bg.id).unwrap().cpu_ptr=original;
        assert!(b.manet_over(&mut stream,cmd,dst,bg,src).is_err());
        assert_eq!(b.transport().mock.manifest_flex_attempts,0);
        for n in 1..=2 {
            assert_eq!(b.manet_over(&mut stream,cmd,src,bg,dst).unwrap(),0x5300+n);
            let bytes=b.read_bo(cmd,0,56).unwrap();
            b.transport_mut().wire.extend_from_slice(&bytes);
        }
        write_trace("imports.bin",&b);
        for t in [dst,bg,src,cmd]{b.free_bo(t).unwrap();}
        drop(b);drop(storage);
    }

    #[test]
    fn bad_receipts_close_the_stream(){
        for fault in [Fault::Low,Fault::High,Fault::Stale,Fault::Truncated,Fault::FailWait,Fault::ExtraWait] {
            let (mut b,[cmd,src,bg,dst])=setup(None);
            let mut stream=ManetOverStream::default();
            assert_eq!(b.manet_over(&mut stream,cmd,src,bg,dst).unwrap(),0x5301);
            b.transport_mut().fault=fault;
            assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
            b.transport_mut().fault=Fault::None;
            assert!(b.manet_over(&mut stream,cmd,src,bg,dst).is_err());
            assert!(stream.uncertain);
            assert_eq!((stream.seq,stream.fence),(1,0x5301));
            assert_eq!(b.transport().mock.manifest_flex_attempts,2);
            assert_eq!(b.transport().mock.wait_fence_calls,
                if matches!(fault,Fault::FailWait|Fault::ExtraWait){2}else{1});
        }
    }
}
