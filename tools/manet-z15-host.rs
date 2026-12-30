#![allow(dead_code)]
#[path="../ref/NativeMetal-z6/rust/backend-xnu-adreno/src/abi.rs"]
mod abi;
use abi::*;
use std::sync::atomic::{fence, Ordering};
use std::collections::HashMap;

#[derive(Debug)]
enum XnuAdrenoError {InvalidBoHandle}
#[derive(Clone, Copy, PartialEq)]
struct NmResourceToken {id:u64}
struct Bo {token:NmResourceToken, handle:u64, iova:u64, size_bytes:u64, is_imported:bool}
trait XnuAdrenoTransport {
    fn step(&self)->u32;
    fn call_tunnel(&mut self,m:u32,data:&[u8],out:&mut [u8])->Result<usize,XnuAdrenoError>;
}
struct Wire {step:u32, fault:u32}
impl XnuAdrenoTransport for Wire {
    fn step(&self)->u32{self.step}
    fn call_tunnel(&mut self,m:u32,data:&[u8],out:&mut [u8])->Result<usize,XnuAdrenoError>{
        self.step+=1;
        let words:Vec<u64>=data.chunks_exact(8).map(|p| u64::from_le_bytes(p.try_into().unwrap())).collect();
        let frame=1+(self.step-1)/3;
        let fence=4+frame as u64;
        if self.step%3==1 {
            assert_eq!(m,21);
            assert_eq!(words,[0x200000001,7,2,0,0,frame as u64,3,0x1001a0000,3980,1,0x4000000100000004,0,2,0x8000000400000004,0]);
            out.copy_from_slice(&(if frame==2 && self.fault==1 {5u64}else{fence}).to_le_bytes());
            return Ok(if frame==2 && self.fault==2 {4}else{8});
        }
        assert_eq!(m,6);
        assert_eq!(words,[fence,if self.step%3==2 {0}else{1000000000}]);
        if frame==2 && self.fault==3 {return Err(XnuAdrenoError::InvalidBoHandle)}
        Ok(0)
    }
}
struct XnuAdrenoBackend<T> {bos:HashMap<u64,Bo>,transport:T}
impl<T:XnuAdrenoTransport> XnuAdrenoBackend<T>{
    fn queue_id(&self)->u64{2}
    fn write_bo(&self,t:NmResourceToken,off:u64,data:&[u8])->Result<(),XnuAdrenoError>{
        assert_eq!((t.id,off,data.len()),(3,0,3980));
        let expected=if self.transport.step()==0 {include_bytes!("../out/z15-parts/draw.bin")}
            else {include_bytes!("../out/z15-parts/second.bin")};
        assert_eq!(data, expected);
        Ok(())
    }
}
include!("manet-z15-backend.rs");
fn main(){
    for fault in 0..5 {
        let mut b=XnuAdrenoBackend{bos:HashMap::new(),transport:Wire{step:0,fault}};
        for id in 1..=3 {
            b.bos.insert(id,Bo{token:NmResourceToken{id},handle:id,iova:0x100200000-id*131072,size_bytes:131072,is_imported:false});
        }
        let dst=NmResourceToken{id:2};
        assert!(b.manet_render(dst,0).is_err());
        assert_eq!(b.manet_render(dst,1).unwrap(),5);
        assert_eq!(b.transport.step,3);
        let result=b.manet_render(NmResourceToken{id:if fault==4 {1}else{2}},2);
        if fault==0 {
            assert_eq!(result.unwrap(),6);
            assert!(b.manet_render(dst,3).is_err());
            assert_eq!(b.transport.step,6);
        } else {assert!(result.is_err())}
    }
    println!("z15 Rust: two manifests, distinct IBs, waits, bad and short replies, wrong target and bounds OK");
}
