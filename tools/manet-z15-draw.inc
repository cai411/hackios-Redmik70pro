    if (_ended || !_cmdBuf || !_cmdBuf->_batch || !_slots || !_pipeline ||
        !_pipeline->_manetFixed ||
        (_pipeline->_manetFrame==1 ? manet_z15_receipt()!=0 :
         (_pipeline->_manetFrame!=2 || manet_z15_receipt()!=5)) || _hasDrawnInPass || _renderWidth!=64 || _renderHeight!=64 ||
        primitiveType!=MTLPrimitiveTypeTriangle || vertexStart || vertexCount!=3 ||
        instanceCount!=1 || baseInstance || !_slots->vertexBuffers[0] ||
        _slots->vertexBuffers[0]->_res.gpu_va!=0x1001e0000ULL || _slots->vertexOffsets[0]!=16384 ||
        !_colorAttachments[0] || _colorAttachments[0]->_res.gpu_va!=0x1001c4000ULL ||
        _colorAttachments[0]->_bytesPerRow!=256 || _colorAttachments[0].pixelFormat!=MTLPixelFormatBGRA8Unorm) {
        [self _recordError:NM_V2_ERR_INVALID_ARG message:@"manet fixed pass mismatch"];
        return;
    }
    int32_t rc = nm_v2_batch_draw_primitives(_cmdBuf->_batch,NM_PRIM_TRIANGLE_LIST,
        (uint32_t)vertexStart,(uint32_t)vertexCount,(uint32_t)instanceCount,(uint32_t)baseInstance);
    if (rc!=NM_V2_OK) {
        [self _recordError:rc message:@"manet draw failed"];
        return;
    }
    nm_v2_cb_retain_fast(_cmdBuf, _slots->vertexBuffers[0]);
    _hasDrawnInPass=YES;
    _cmdBuf->_diagDrawCount++;
    _cmdBuf->_hasGpuCommands=YES;
}
