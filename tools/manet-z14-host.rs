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
    fn call_tunnel(&mut self,m:u32,data:&[u8],out:&mut [u8])->Result<usize,XnuAdrenoError>;
}
struct Wire {step:u32, fault:u32}
impl XnuAdrenoTransport for Wire {
    fn call_tunnel(&mut self,m:u32,data:&[u8],out:&mut [u8])->Result<usize,XnuAdrenoError>{
        self.step+=1;
        let words:Vec<u64>=data.chunks_exact(8).map(|p| u64::from_le_bytes(p.try_into().unwrap())).collect();
        if self.step==1 {
            assert_eq!(m,21);
            assert_eq!(words,[0x200000001,7,2,0,0,1,3,0x1001a0000,3980,1,0x4000000100000004,0,2,0x8000000400000004,0]);
            out.copy_from_slice(&(if self.fault==1 {4u64}else{5u64}).to_le_bytes());
            return Ok(if self.fault==2 {4}else{8});
        }
        assert_eq!(m,6);
        assert_eq!(words,[5,if self.step==2 {0}else{1000000000}]);
        if self.fault==3 {return Err(XnuAdrenoError::InvalidBoHandle)}
        Ok(0)
    }
}
struct XnuAdrenoBackend<T> {bos:HashMap<u64,Bo>,transport:T}
impl<T> XnuAdrenoBackend<T>{
    fn queue_id(&self)->u64{2}
    fn write_bo(&self,t:NmResourceToken,off:u64,data:&[u8])->Result<(),XnuAdrenoError>{
        assert_eq!((t.id,off,data.len()),(3,0,3980));
        assert_eq!(data, include_bytes!("../out/z14-parts/draw.bin"));
        Ok(())
    }
}
include!("manet-z14-backend.rs");
fn main(){
    for fault in 0..5 {
        let mut b=XnuAdrenoBackend{bos:HashMap::new(),transport:Wire{step:0,fault}};
        for id in 1..=3 {
            b.bos.insert(id,Bo{token:NmResourceToken{id},handle:id,iova:0x100200000-id*131072,size_bytes:131072,is_imported:false});
        }
        let result=b.manet_render(NmResourceToken{id:if fault==4 {1}else{2}});
        if fault==0 {assert_eq!(result.unwrap(),5);assert_eq!(b.transport.step,3)}
        else {assert!(result.is_err())}
    }
    println!("z14 Rust wire, packets, both waits, bad fence, short reply, wait failure and wrong target OK");
}
