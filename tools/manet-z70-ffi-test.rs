#[cfg(test)]
#[test]
fn manet70_pair_registry() {
    let mut dev=core::ptr::null_mut();
    assert_eq!(nm_v2_device_create(0,&mut dev),0);
    let mut v=[NmV2ResourceInfo::default();4];
    let tex=ResourceKind::Texture2D as u16;
    let bytes=3328u64*1792;
    let mut fence=0;
    let send=|items:&[NmV2ResourceInfo;4],f:&mut u64| unsafe {
        manet_z70_pair_over(dev,items.as_ptr(),f)
    };
    let destroy=|x:NmV2ResourceInfo|assert_eq!(nm_v2_resource_destroy(dev,x.token_id,
        x.token_generation,x.token_kind,x.token_flags),0);
    assert_eq!(nm_v2_resource_alloc(dev,ResourceKind::Buffer as u16,16384,16384,
        PixelFormat::None as u16,16384,1,16384,0,&mut v[0]),0);
    for r in &mut v[1..] {
        assert_eq!(nm_v2_resource_alloc(dev,tex,bytes,16384,80,828,1792,3328,0,r),0);
    }
    let mut alt=v;
    alt[1].token_generation+=1;
    assert_ne!(send(&alt,&mut fence),0);
    alt=v;alt[1]=v[3];
    assert_ne!(send(&alt,&mut fence),0);
    alt=v;alt[2].gpu_va+=4096;
    assert_ne!(send(&alt,&mut fence),0);
    assert_eq!(send(&v,&mut fence),0);
    assert_eq!(fence,0x5301);
    assert_eq!(send(&v,&mut fence),0);
    assert_eq!(fence,0x5302);
    let r=v[1];
    let view=|offset:u64,h:u32,info:&mut NmV2ResourceInfo|assert_eq!(nm_v2_resource_create_view(
        dev,r.token_id,r.token_generation,r.token_kind,r.token_flags,tex,
        offset,3328*h as u64,80,828,h,3328,info),0);
    alt=v;view(3328*64,1728,&mut alt[1]);
    assert_ne!(send(&alt,&mut fence),0);
    assert_eq!(fence,0);
    destroy(alt[1]);
    view(0,1792,&mut alt[1]);
    assert_ne!(send(&v,&mut fence),0);
    assert_eq!(send(&alt,&mut fence),0);
    assert_eq!(fence,0x5303);
    destroy(alt[1]);
    assert_ne!(send(&alt,&mut fence),0);
    for x in v {destroy(x);}
    nm_v2_device_destroy(dev);
}
