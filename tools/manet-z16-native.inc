// Private extension. Only the locally created, empty command buffer may own
// this stream. Its last A2D retirement is independent of the 3D Metal tickets.
extern "C" unsigned manet_z16_present(id<MTLCommandQueue> q, uint32_t *receipt) {
    if (!receipt || ![q isKindOfClass:[NMV2CommandQueue class]]) return 0;
    NMV2CommandBuffer *cb = (NMV2CommandBuffer *)[q commandBuffer];
    if (!cb || cb->_queue != q || !cb->_deviceState || !cb->_deviceState->_dev ||
        !cb->_batch || nm_v2_batch_op_count(cb->_batch)) return 0;
    cb->_manetDesktop = YES;
    [cb commit];
    memcpy(receipt, cb->_manetStats, sizeof(cb->_manetStats));
    return (unsigned)cb.status;
}
