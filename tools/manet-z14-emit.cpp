// Offline specialization of NativeMetal's sysmem renderer for the manet A750.
#include <cassert>
#include <cstdio>
#include "native_metal/command_batch.h"
#include "pm4_a740/ib_writer.hpp"
#include "pm4_a740/pm4_a740_cabi.h"

int main() {
    using namespace nm::pm4;
    IbLimits limits{4096,64,128,16};
    limits.chip_id=NM_ADRENO750_CHIP_ID;
    IbWriter writer(limits);
    assert(writer.ensure_budget(3000,0,0,NM_IB_SEG_CONTAINS_RENDER_PASS)==NM_EMIT_OK);
    NmRenderPassBeginPayload pass{};
    pass.render_mode=NM_RENDER_MODE_SYSMEM;
    pass.color_count=pass.sample_count=1;
    pass.render_width=pass.render_height=64;
    auto &rt=pass.colors[0];
    rt.va=0x1001c4000ULL;
    rt.size_bytes=rt.array_pitch_bytes=16384;
    rt.width=rt.height=64;
    rt.stride_bytes=256;
    rt.pixel_format=NM_FMT_BGRA8_UNORM;
    rt.layout=NM_LAYOUT_LINEAR;
    rt.load_action=NM_LOAD_ACTION_CLEAR;
    rt.store_action=NM_STORE_ACTION_STORE;
    rt.clear_value[2]=rt.clear_value[3]=0x3f800000;
    assert(emit_sysmem_render_pass_begin(writer,pass)==NM_EMIT_OK);
    NmRenderPipelinePayload pso{};
    pso.vs_va=0x61047000;
    pso.fs_va=0x61047100;
    pso.vs_constlen_vec4s=8;
    pso.fs_constlen_vec4s=4;
    pso.vs_instrlen=pso.fs_instrlen=1;
    pso.vs_full_regs=3;
    pso.fs_full_regs=1;
    pso.fs_flags=2;
    pso.vpc_stride=4;
    pso.psize_loc=255;
    pso.vs_out_count=1;
    pso.vfd_vertex_regid=pso.vfd_instance_regid=pso.ps_ij_persp_pixel_regid=0xfc;
    pso.vs_out_reg[0]=0xf00;
    pso.sample_count=1;
    pso.color_write_mask=15;
    pso.src_rgb_factor=pso.src_alpha_factor=NM_BLEND_ONE;
    pso.mrt0_format=NM_FMT_BGRA8_UNORM;
    assert(emit_render_pipeline_state(writer,pso)==NM_EMIT_OK);
    NmViewportScissorPayload vp{};
    vp.width=vp.height=64;
    vp.zfar=1;
    vp.scissor_w=vp.scissor_h=64;
    vp.viewport_count=1;
    assert(emit_viewport_scissor_state(writer,vp)==NM_EMIT_OK);
    NmVertexInputPayload vi{};
    vi.binding_count=vi.attr_count=1;
    vi.bindings[0].va=0x1001e4000ULL;
    vi.bindings[0].size_bytes=48;
    vi.bindings[0].stride=16;
    vi.attrs[0].vertex_format=NM_VTX_FMT_FLOAT4;
    assert(emit_vertex_input_state(writer,vi)==NM_EMIT_OK);
    assert(emit_draw_primitives(writer,NM_PRIM_TRIANGLE_LIST,0,3,1,0)==NM_EMIT_OK);
    assert(emit_sysmem_render_pass_end(writer)==NM_EMIT_OK);
    assert(writer.emit_a740_barrier(true,false,true)==NM_EMIT_OK);
    SegmentedBatch batch{};
    assert(writer.finish(batch)==NM_EMIT_OK);
    assert(batch.segments.size()==1 && batch.words.size()<3072);
    for(auto word:batch.words)printf("%08x\n",word);
}
