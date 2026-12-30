// Keep the custom display worker outside Metal's command buffer machinery.
// This reports only the status of the display worker, never a CA draw fence.
extern "C" int32_t manet_z16_step(NmV2Device *, uint32_t, uint32_t *);
extern "C" unsigned manet_z16_present(id<MTLCommandQueue> q, uint32_t *receipt) {
    if (!receipt || ![q isKindOfClass:[NMV2CommandQueue class]]) return 0;
    NMV2DeviceState *state = nm_v2_state(q.device);
    if (!state || !state->_dev) return 0;
    uint32_t stats[4] = {};
    for (unsigned i = 0; i < 1200; ++i) {
        if (manet_z16_step(state->_dev, i == 0, stats)) break;
        if (stats[0] == 2) {
            memcpy(receipt, stats, sizeof(stats));
            return MTLCommandBufferStatusCompleted;
        }
        usleep(20000);
    }
    return MTLCommandBufferStatusError;
}
