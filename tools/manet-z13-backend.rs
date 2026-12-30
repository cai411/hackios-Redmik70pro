// Dedicated synchronous bring-up profile for manet z12a's one-shot kernel.
impl<T: XnuAdrenoTransport> XnuAdrenoBackend<T> {
    pub fn manet_copy(&mut self, src: NmResourceToken, dst: NmResourceToken)
        -> Result<u64, XnuAdrenoError>
    {
        let bad = || XnuAdrenoError::InvalidBoHandle;
        if self.queue_id() != 2 || self.bos.len() != 3 {
            return Err(bad());
        }
        let resolve = |token: NmResourceToken, handle, va| {
            self.bos.get(&token.id).filter(|b| b.token == token && b.handle == handle &&
                b.iova == va && !b.is_imported && b.size_bytes == 131072).ok_or_else(bad)
        };
        let source = resolve(src, 1, 0x1001e0000u64)?;
        let dest = resolve(dst, 2, 0x1001c0000u64)?;
        let ib = self.bos.values().find(|b| b.handle == 3 && !b.is_imported &&
            b.size_bytes == 131072 && b.iova == 0x1001a0000).ok_or_else(bad)?;
        let mut packets = [0u32; 144];
        for (i, packet) in packets.chunks_exact_mut(6).enumerate() {
            let offset = 16384 + 4096 * i as u64;
            let s = source.iova + offset;
            let d = dest.iova + offset;
            packet.copy_from_slice(&[0x70758005,1024,s as u32,(s>>32) as u32,d as u32,(d>>32) as u32]);
        }
        let header = NativeAdrenoAbiSubmitManifestFlexHdr {
            buffer_count:1, access_count:2, queue:self.queue_id(), manifest_seq:1,
            manifest_flags:manifest_flags::HAS_MANIFEST | manifest_flags::COMPLETE | manifest_flags::HAS_CPU_TAGS,
            ..Default::default()
        };
        let buf = NativeAdrenoAbiSubmitBuffer {handle:ib.handle,iova:ib.iova,bytes:576};
        let read = NativeAdrenoAbiSubmitAccess {handle:source.handle,offset_pages:4,pages_and_flags:access_flags::READ|24,cpu_tag:0};
        let write = NativeAdrenoAbiSubmitAccess {handle:dest.handle,offset_pages:4,pages_and_flags:access_flags::WRITE|24,cpu_tag:0};
        let mut wire = [0u8;120];
        wire[..48].copy_from_slice(as_bytes(&header));
        wire[48..72].copy_from_slice(as_bytes(&buf));
        wire[72..96].copy_from_slice(as_bytes(&read));
        wire[96..].copy_from_slice(as_bytes(&write));
        let bytes = unsafe { core::slice::from_raw_parts(packets.as_ptr().cast::<u8>(),576) };
        self.write_bo(ib.token,0,bytes)?;
        fence(Ordering::SeqCst);
        let mut reply = NativeAdrenoAbiSubmitReply::default();
        let n = self.transport.call_tunnel(method::SUBMIT_MANIFEST_FLEX,&wire,as_bytes_mut(&mut reply))?;
        if n != 8 || reply.fence != 5 { return Err(bad()); }
        for timeout_ns in [0,1_000_000_000] {
            let wait = NativeAdrenoAbiWaitFence { fence:reply.fence,timeout_ns };
            self.transport.call_tunnel(method::WAIT_FENCE,as_bytes(&wait),&mut [])?;
        }
        fence(Ordering::SeqCst);
        Ok(reply.fence)
    }
}
