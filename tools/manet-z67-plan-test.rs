    #[test]
    fn manet_67_desktop_layers() {
        let mut reg = ResourceRegistry::new(1, MemoryLimits::default());
        let mut texture = |id| register(&mut reg, id, ResourceKind::Texture2D, 3328 * 1792, 828, 1792);
        let rt = texture(1);
        let bg = texture(2);
        let fg = texture(3);
        let t = Toks {
            rt,
            vs: register(&mut reg, 4, ResourceKind::ShaderBinary, 4096, 4096, 1),
            fs: register(&mut reg, 5, ResourceKind::ShaderBinary, 4096, 4096, 1),
            vb: register(&mut reg, 6, ResourceKind::Buffer, 65536, 65536, 1),
            ubo: register(&mut reg, 7, ResourceKind::Buffer, 65536, 65536, 1),
            pool: register(&mut reg, 8, ResourceKind::DescriptorPool, 65536, 65536, 1),
            tex: bg,
        };
        let mut plan = new_plan();
        let color = [RenderPassAttachment {
            texture: rt, resolve_texture: None, load_action: LoadAction::Clear,
            store_action: StoreAction::Store, clear_value: [0; 4],
        }];
        plan.begin_render_pass_from_parts(&color,None,828,1792,1,RenderMode::Sysmem,0,0,false,0).unwrap();
        for (idx, source) in [bg,fg].into_iter().enumerate() {
            let mut pipeline = pso(&t);
            if idx == 1 {
                pipeline.blend_enable = true;
                pipeline.dst_rgb_factor = BlendFactor::OneMinusSrcAlpha;
                pipeline.dst_alpha_factor = BlendFactor::OneMinusSrcAlpha;
            }
            plan.bind_render_pipeline_sds_slice(pipeline,None,None,None,&[],0,0,0,None).unwrap();
            plan.set_viewport_and_scissor(
                ViewportRect {origin_x:0.0,origin_y:0.0,width:828.0,height:1792.0,znear:0.0,zfar:1.0},
                ScissorRect {x:0,y:0,width:828,height:1792},0).unwrap();
            plan.set_graphics_bindless_at_iter(0,t.pool,4096 * idx as u64,4096,
                [(source,ACCESS_READ),(t.ubo,ACCESS_READ)].into_iter()).unwrap();
            plan.set_vertex_buffers_slice(
                &[VertexBufferBindingSpec {buffer:t.vb,offset:0,stride:16,per_instance:false}],
                &[65536],
                &[VertexAttributeSpec {buffer_index:0,offset:0,format:VertexFormat::Float2,dst_regid:0},
                  VertexAttributeSpec {buffer_index:0,offset:8,format:VertexFormat::Float2,dst_regid:4}]).unwrap();
            plan.draw_primitives(PrimitiveType::TriangleStrip,4 * idx as u32,4,1,0).unwrap();
        }
        plan.end_render_pass().unwrap();
        let frozen = plan.freeze_to_batch(&reg,&mut CacheOwnershipTracker::default(),1).unwrap();
        for tex in [rt,bg,fg] {
            assert!(frozen.leases.contains_token(tex.id,tex.generation));
        }
        assert_eq!(frozen.telemetry.sysmem_pass_count,1);
        eprintln!("host planner: 828x1792, pitch=3328, layers=2, commands={}, leases={}, bytes={}",
            frozen.command_count,frozen.leases.len(),frozen.batch_bytes.len());
    }
