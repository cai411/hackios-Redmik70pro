// Two fixed pipelines share a VFD float4 vertex shader.
extern "C" id<MTLRenderPipelineState> manet_z15_pipeline(id<MTLDevice> device, unsigned frame) {
    if (frame!=1 && frame!=2) return nil;
    if (![device isKindOfClass:NSClassFromString(@"NMV2MetalDevice")]) return nil;
    NMV2RenderPipelineState *state = [[NMV2RenderPipelineState alloc] init];
    if (!state) return nil;
    state->_device = device;
    state->_manetFixed = YES;
    state->_manetFrame = frame;
    return state;
}
