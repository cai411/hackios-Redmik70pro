// A linear BGRA8 over operation. The manifest names four resources owned
// by one queue. The kernel interprets only this data, never an IB packet.
#pragma once
namespace manet69 {
constexpr unsigned Width=828, Height=1792, Pitch=3328;
constexpr unsigned Bytes=Pitch*Height, Pages=Bytes/4096;
struct Access {
    uint64_t handle;
    uint32_t offset, mode;
    uint64_t tag;
};
struct Flex {
    uint32_t count,accesses,flags,reserved;
    uint64_t queue,dependency,timeout,sequence;
    uint64_t ib,iova,bytes;
    Access access[4];  // descriptor, foreground, background, destination
};
struct Over {
    uint32_t opcode,format,width,height,pitch,flags;
    uint64_t sequence,front,back,out;
};
static_assert(sizeof(Flex)==168 && sizeof(Over)==56 && Bytes==Z18_PAYLOAD,"linear desktop ABI");
constexpr uint32_t OverOp=0x69324642u, BGRA=0x42475241u;
inline bool valid(const Flex &f,uint64_t previous) {
    if(f.count!=1 || f.accesses!=4 || f.flags!=7 || f.reserved || f.queue!=3 ||
       f.dependency || f.timeout || !f.sequence || f.sequence!=previous+1 ||
       !f.ib || f.bytes!=sizeof(Over) || f.access[0].handle!=f.ib ||
       !z18_range(f.iova,16384))return false;
    for(unsigned i=0;i<4;i++){
        const auto &a=f.access[i];
        const uint32_t required=(i==3?0x80000000u:0x40000000u)|(i?Pages:1u);
        if(!a.handle || a.offset || a.mode!=required || a.tag)return false;
        for(unsigned j=0;j<i;j++)if(f.access[j].handle==a.handle)return false;
    }
    return true;
}
inline bool descriptor(const Flex &f,const Over &o){
    return o.opcode==OverOp && o.format==BGRA && o.width==Width && o.height==Height &&
           o.pitch==Pitch && !o.flags && o.sequence==f.sequence &&
           o.front==f.access[1].handle && o.back==f.access[2].handle && o.out==f.access[3].handle;
}
}
