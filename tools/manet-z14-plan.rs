impl CommandPlan {
    pub fn manet_pass(&self) -> Option<NmResourceToken> {
        let [
            PlannedOp::BeginPass { pass_id, desc: Some(index), array_len:1, .. },
            PlannedOp::DrawPrimitives { prim_type:PrimitiveType::TriangleList,
                vertex_start:0, vertex_count:3, instance_count:1, base_instance:0 },
            PlannedOp::EndPass {pass_id:end}
        ] = self.ops.as_slice() else { return None };
        let rp = self.arenas.pass_descs.get(*index as usize)?;
        let [color] = rp.color_attachments.as_slice() else { return None };
        if pass_id != end || rp.render_width != 64 || rp.render_height != 64 ||
           rp.sample_count != 1 || rp.depth_stencil_attachment.is_some() ||
           color.load_action != LoadAction::Clear || color.store_action != StoreAction::Store ||
           color.resolve_texture.is_some() || color.clear_value != [0,0,0x3f800000,0x3f800000] {
            return None;
        }
        Some(color.texture)
    }
}
