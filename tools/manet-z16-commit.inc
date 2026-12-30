    if (_manetDesktop) {
        if (_status != MTLCommandBufferStatusNotEnqueued) return;
        _status = MTLCommandBufferStatusCommitted;
        // One producer on backboardd's utility queue. Sleep between polls,
        // never under a device mutex, never on the CA display thread.
        for (unsigned i=0; i<1200; ++i) {
            if (manet_z16_step(_deviceState->_dev, i==0, _manetStats)) break;
            if (_manetStats[0]==2) {
                _status = MTLCommandBufferStatusCompleted;
                return;
            }
            _status = MTLCommandBufferStatusScheduled;
            usleep(20000);
        }
        _error=nm_make_error(NM_V2_ERR_BACKEND, @"desktop service did not retire");
        _status=MTLCommandBufferStatusError;
        return;
    }
