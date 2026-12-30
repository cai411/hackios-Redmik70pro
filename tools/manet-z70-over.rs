// One stream per renderer connection. The caller owns the exclusive lease on
// all four roots through completion, including the dedicated descriptor BO.
// Only call for a known premultiplied source-over operation on linear roots.
// This operation is independent of the ordinary Metal command/fence timeline.
#[derive(Default)]
pub struct ManetOverStream {
    seq: u64,
    fence: u64,
    uncertain: bool,
}

impl<T: XnuAdrenoTransport> XnuAdrenoBackend<T> {
    pub fn manet_over(
        &mut self, stream: &mut ManetOverStream, descriptor: NmResourceToken,
        front: NmResourceToken, back: NmResourceToken, out: NmResourceToken,
    ) -> Result<u64, XnuAdrenoError> {
        use native_metal_schema::{ImageLayout, PixelFormat, ResourceKind};
        const SIZE: u64 = 3328*1792;
        let invalid = || XnuAdrenoError::InvalidBoHandle;
        if self.queue_id()!=3 || self.device_info().chip_id!=0x43051401 ||
            self.params().flags & 0x40000049 != 0x40000049 ||
            stream.uncertain || stream.seq>=96 || self.pending_ib_count()!=0 {
            return Err(invalid());
        }
        let mut handles=[0u64;4];
        let mut addresses=[0u64;4];
        let mut views=[0u64;4];
        let tokens=[descriptor,front,back,out];
        let sizes=[16384,SIZE,SIZE,SIZE];
        for (i,&token) in tokens.iter().enumerate() {
            let d=self.bo_descriptor(token).ok_or_else(invalid)?;
            let b=self.bos.get(&token.id).ok_or_else(invalid)?;
            let needed=if i==3 {2} else {1};
            let view=b.cpu_ptr.ok_or_else(invalid)? as u64;
            if d.token!=token || d.gpu_addr.address_space_generation!=b.as_generation ||
                d.gpu_addr.size_bytes!=sizes[i] || b.size_bytes!=sizes[i] ||
                b.handle==0 || handles.contains(&b.handle) ||
                b.iova!=d.gpu_addr.va || b.iova & 4095 !=0 || b.iova<0x100000000 ||
                b.iova>0x102000000-sizes[i] || d.layout!=ImageLayout::Linear as u16 ||
                d.visibility.gpu_access_mask & needed == 0 ||
                view==0 || view.checked_add(sizes[i]).is_none() ||
                (b.is_imported && (view & 16383 != 0 || b.cpu_token.is_some())) ||
                (!b.is_imported && b.cpu_token.unwrap_or(0)==0) {
                return Err(invalid());
            }
            for j in 0..i {
                // Two imported handles can still refer to the same CPU image.
                // The kernel separately checks the underlying memory objects.
                if (b.iova<addresses[j]+sizes[j] && addresses[j]<b.iova+sizes[i]) ||
                   (view<views[j]+sizes[j] && views[j]<view+sizes[i]) {
                    return Err(invalid());
                }
            }
            if i==0 {
                if b.is_imported || token.kind!=ResourceKind::Buffer as u16 ||
                    d.visibility.cpu_access_mask & 2==0 {return Err(invalid());}
            } else if token.kind!=(if b.is_imported {ResourceKind::ExternalIoSurface}
                                   else {ResourceKind::Texture2D}) as u16 ||
                      d.pixel_format!=PixelFormat::Bgra8Unorm as u16 ||
                      (d.width,d.height,d.stride_bytes)!=(828,1792,3328) {
                return Err(invalid());
            }
            handles[i]=b.handle;
            addresses[i]=b.iova;
            views[i]=view;
        }
        let seq=stream.seq+1;
        let mut op=[0u8;56];
        for (dst,v) in op[..24].chunks_exact_mut(4).zip([0x69324642u32,0x42475241,828,1792,3328,0]) {
            dst.copy_from_slice(&v.to_le_bytes());
        }
        for (dst,v) in op[24..].chunks_exact_mut(8).zip([seq,handles[1],handles[2],handles[3]]) {
            dst.copy_from_slice(&v.to_le_bytes());
        }
        let mut manifest=[0u8;168];
        let hdr=NativeAdrenoAbiSubmitManifestFlexHdr {
            buffer_count:1,access_count:4,manifest_flags:7,reserved:0,queue:3,
            wait_fence:0,wait_timeout_ns:0,manifest_seq:seq,
        };
        let ib=NativeAdrenoAbiSubmitBuffer{handle:handles[0],iova:addresses[0],bytes:56};
        manifest[..48].copy_from_slice(as_bytes(&hdr));
        manifest[48..72].copy_from_slice(as_bytes(&ib));
        for (i,entry) in manifest[72..].chunks_exact_mut(24).enumerate() {
            let pages=if i==0 {1} else {(SIZE/4096) as u32};
            let access=NativeAdrenoAbiSubmitAccess {
                handle:handles[i],offset_pages:0,cpu_tag:0,
                pages_and_flags:pages | if i==3 {0x80000000} else {0x40000000},
            };
            entry.copy_from_slice(as_bytes(&access));
        }
        self.write_bo(descriptor,0,&op)?;
        let mut reply=[0u8;8];
        // A protocol failure may have arrived after acceptance. Prevent
        // another operation on this stream until its connection is retired.
        stream.uncertain=true;
        let n=self.transport.call_tunnel(method::SUBMIT_MANIFEST_FLEX,&manifest,&mut reply)?;
        let fence=u64::from_le_bytes(reply);
        if n!=8 || !(0x5301..=0x5360).contains(&fence) || fence<=stream.fence {
            return Err(invalid());
        }
        let wait=NativeAdrenoAbiWaitFence {fence,timeout_ns:40_000_000};
        if self.transport.call_tunnel(method::WAIT_FENCE,as_bytes(&wait),&mut [])?!=0 {
            return Err(invalid());
        }
        stream.fence=fence;
        stream.seq=seq;
        stream.uncertain=false;
        Ok(fence)
    }
}
