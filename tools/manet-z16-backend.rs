// One bounded stream of presentation jobs. The display driver owns the
// IOSurfaces. No user pointers, packet bytes or GPU addresses cross this ABI.
impl<T: XnuAdrenoTransport> XnuAdrenoBackend<T> {
    pub fn manet_desktop(&mut self, arm: bool) -> Result<[u32; 4], XnuAdrenoError> {
        let bad = || XnuAdrenoError::InvalidBoHandle;
        if self.queue_id() != 2 || !self.bos.is_empty() { return Err(bad()); }
        let params = [2u32, arm as u32, 828, 1792, 384, 56, 900, 1];
        let mut buf = [0u8;32];
        for (chunk, word) in buf.chunks_exact_mut(4).zip(params) {
            chunk.copy_from_slice(&word.to_le_bytes());
        }
        let mut out = [0u8;16];
        if self.transport.call_tunnel(0x5a160001,&buf,&mut out)? != out.len() {
            return Err(bad());
        }
        let mut r = [0u32;4];
        for (i,chunk) in out.chunks_exact(4).enumerate() {
            r[i] = u32::from_le_bytes(chunk.try_into().map_err(|_| bad())?);
        }
        if !(1..=2).contains(&r[0]) || r[1] > 900 ||
            (r[0] == 2 && (r[1] == 0 || r[2] != 0x3800 + r[1] || r[3] == 0)) {
            return Err(bad());
        }
        Ok(r)
    }
}
