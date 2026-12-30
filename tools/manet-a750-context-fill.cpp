// Offline only. Generate one bounded linear A2D probe using the local SnapMetal tree.
#include "snapmetal/a750_context.hpp"
#include "snapmetal/pm4_encoder.hpp"
#include <cstdio>
int main() {
    uint32_t words[512]={};
    snapmetal::Pm4Stream stream(words,512);
    snapmetal::kmd::AbiDeviceInfo info{};
    if(!snapmetal::a750::A750Context::emit_preamble(stream,info))return 2;
    snapmetal::a750::A2dSolidFillDesc fill{};
    fill.dst_iova=0x61049400;
    fill.pitch_bytes=256;
    fill.width=64;
    fill.height=8;
    fill.clear_rgba[0]=0x39;
    fill.clear_rgba[1]=0x80;
    fill.clear_rgba[2]=0x39;
    fill.clear_rgba[3]=0xff;
    if(!snapmetal::a750::A750Context::emit_a2d_solid_fill(stream,fill))return 1;
    for(size_t i=0;i<stream.size_dwords();i++)
        std::printf("0x%08x,%s",words[i],(i%6)==5?"\n":" ");
    std::puts("");
}
