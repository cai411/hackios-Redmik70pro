// Exercise the actual QuartzCore AIR slice without a GPU or Vulkan loader.
use metal2vulkan::device::{Device,DeviceDescription,DevicePolicy};
use metal2vulkan::library::{FunctionStage,Library};
use metal2vulkan::metal::{PixelFormat,VertexFormat};
use metal2vulkan::pipeline::{VertexDescriptor,VertexAttributeDescriptor,VertexBufferLayoutDescriptor,TileRenderPipelineDescriptor};
use metal2vulkan::pipeline::{ComputePipelineDescriptor,RenderPipelineDescriptor,ColorAttachmentDescriptor,FunctionDescriptor,StageSource};
use metal2vulkan::Budget;
use std::{fs,env,time::{Instant,Duration}};
fn main() {
    let bytes=fs::read("QuartzCore.air64.metallib").unwrap();
    let lib=Library::parse(&bytes).expect("AIR64 library");
    let profile=fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
    let desc=DeviceDescription::from_khronos_json(&profile,None).unwrap();
    let dev=Device::from_queries(desc,DevicePolicy::default()).unwrap();
    let source=|s:&str|StageSource::Function(FunctionDescriptor::new(lib.function(s).unwrap()));
    let diagnostic=env::args().nth(2).as_deref()==Some("--layout-probe");
    let prefix=if diagnostic {"layout"}else{"stage"};
    println!("profile=runtime-floor candidate_layouts={diagnostic}");
    let mut count=[0u32;5];
    for f in lib.functions() {
        count[0]+=1;
        let name=&f.name;
        let budget=Budget::with_deadline(Instant::now().checked_add(Duration::from_secs(10)));
        let (k,result)=match f.stage {
            FunctionStage::Kernel if diagnostic && name.starts_with("tile_") => {
                let mut d=TileRenderPipelineDescriptor::new(source(name));
                d.color_attachment_formats[0]=Some(PixelFormat::BGRA8Unorm);
                (1,dev.compile_tile_pipeline(&d,&budget).map(|p|vec![p.stage.spirv_bytes()]))
            },
            FunctionStage::Kernel => (1,dev.compile_compute_pipeline(&ComputePipelineDescriptor::new(source(name)),&budget)
                .map(|p|vec![p.stage.spirv_bytes()])),
            FunctionStage::Vertex => {
                let Some(frag)=[name.replace("_vert_","_frag_"),name.replacen("_vert","_frag",1)].into_iter()
                    .find(|s|lib.functions().any(|x|x.name==*s && x.stage==FunctionStage::Fragment)) else {continue};
                let mut d=RenderPipelineDescriptor::new(source(name));
                d.fragment=Some(source(&frag));
                d.color_attachments[0]=Some(ColorAttachmentDescriptor::new(PixelFormat::BGRA8Unorm));
                // Candidate descriptors for isolating translation failures only.
                // Never substitute these for the render server's actual layouts.
                if diagnostic && name.starts_with("path_blit_vert") {
                    d.color_attachments[2]=Some(ColorAttachmentDescriptor::new(PixelFormat::BGRA8Unorm));
                }
                if diagnostic && ["upsample_vert","asg_vert","variable_blur_vert"].iter().any(|p|name.starts_with(p)){
                    let mut v=VertexDescriptor::new();
                    v.layouts.insert(0,VertexBufferLayoutDescriptor::new(Some(32)));
                    v.attributes.insert(0,VertexAttributeDescriptor::new(VertexFormat::Float4,0,0));
                    v.attributes.insert(1,VertexAttributeDescriptor::new(VertexFormat::Float4,16,0));
                    d.vertex_descriptor=Some(v);
                }
                (3,dev.compile_render_pipeline(&d,&budget).map(|p|p.stages.iter().map(|s|s.spirv_bytes()).collect()))
            },
            _=>continue,
        };
        match result {
            Ok(stages)=>{
                assert_eq!(stages.len(),if k==1 {1}else{2});
                for (idx,s) in stages.iter().enumerate() {
                    assert!(s.len()>=20 && s.len()%4==0 && s[..4]==[3,2,35,7]);
                    fs::write(format!("{prefix}-{}-{idx}.spv",count[0]),s).unwrap();
                }
                println!("OK {} {:?} {name}",count[0],f.stage);
                count[k]+=1;
            },
            Err(e)=>{println!("ERR {} {:?} {name} {e}",count[0],f.stage);count[k+1]+=1;}
        }
    }
    println!("functions={} kernels_ok={} kernels_failed={} pairs_ok={} pairs_failed={}",count[0],count[1],count[2],count[3],count[4]);
}
