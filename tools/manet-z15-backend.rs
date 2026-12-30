// Dedicated synchronous bring-up profile for two consecutive manet z15 passes.
impl<T: XnuAdrenoTransport> XnuAdrenoBackend<T> {
    pub fn manet_render(&mut self, dst: NmResourceToken, sequence: u64)
        -> Result<u64, XnuAdrenoError>
    {
        let bad = || XnuAdrenoError::InvalidBoHandle;
        if !(1..=2).contains(&sequence) || self.queue_id() != 2 || self.bos.len() != 3 {
            return Err(bad());
        }
        let resolve = |token: NmResourceToken, handle, va| {
            self.bos.get(&token.id).filter(|b| b.token == token && b.handle == handle &&
                b.iova == va && !b.is_imported && b.size_bytes == 131072).ok_or_else(bad)
        };
        let src = self.bos.values().find(|b| b.handle==1).ok_or_else(bad)?.token;
        let source = resolve(src, 1, 0x1001e0000u64)?;
        let dest = resolve(dst, 2, 0x1001c0000u64)?;
        let ib = self.bos.values().find(|b| b.handle == 3 && !b.is_imported &&
            b.size_bytes == 131072 && b.iova == 0x1001a0000).ok_or_else(bad)?;
        let header = NativeAdrenoAbiSubmitManifestFlexHdr {
            buffer_count:1, access_count:2, queue:self.queue_id(), manifest_seq:sequence,
            manifest_flags:manifest_flags::HAS_MANIFEST | manifest_flags::COMPLETE | manifest_flags::HAS_CPU_TAGS,
            ..Default::default()
        };
        let buf = NativeAdrenoAbiSubmitBuffer {handle:ib.handle,iova:ib.iova,bytes:3980};
        let read = NativeAdrenoAbiSubmitAccess {handle:source.handle,offset_pages:4,pages_and_flags:access_flags::READ|1,cpu_tag:0};
        let write = NativeAdrenoAbiSubmitAccess {handle:dest.handle,offset_pages:4,pages_and_flags:access_flags::WRITE|4,cpu_tag:0};
        let mut wire = [0u8;120];
        wire[..48].copy_from_slice(as_bytes(&header));
        wire[48..72].copy_from_slice(as_bytes(&buf));
        wire[72..96].copy_from_slice(as_bytes(&read));
        wire[96..].copy_from_slice(as_bytes(&write));
        #[cfg(target_os="ios")]
        let bytes = if sequence == 1 { include_bytes!("manet-draw.bin") } else { include_bytes!("manet-second.bin") };
        #[cfg(not(target_os="ios"))]
        let bytes = if sequence == 1 { include_bytes!("../out/z15-parts/draw.bin") } else { include_bytes!("../out/z15-parts/second.bin") };
        self.write_bo(ib.token,0,bytes)?;
        fence(Ordering::SeqCst);
        let mut reply = NativeAdrenoAbiSubmitReply::default();
        let n = self.transport.call_tunnel(method::SUBMIT_MANIFEST_FLEX,&wire,as_bytes_mut(&mut reply))?;
        if n != 8 || reply.fence != 4 + sequence { return Err(bad()); }
        for timeout_ns in [0,1_000_000_000] {
            let wait = NativeAdrenoAbiWaitFence { fence:reply.fence,timeout_ns };
            self.transport.call_tunnel(method::WAIT_FENCE,as_bytes(&wait),&mut [])?;
        }
        fence(Ordering::SeqCst);
        Ok(reply.fence)
    }
}
