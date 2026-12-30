// The only pipeline in this bundle is the kernel-pinned VFD float4 / red IR3 pair.
extern "C" id<MTLRenderPipelineState> manet_z14_pipeline(id<MTLDevice> device) {
    if (![device isKindOfClass:NSClassFromString(@"NMV2MetalDevice")]) return nil;
    NMV2RenderPipelineState *state = [[NMV2RenderPipelineState alloc] init];
    if (!state) return nil;
    state->_device = device;
    state->_manetFixed = YES;
    return state;
}
