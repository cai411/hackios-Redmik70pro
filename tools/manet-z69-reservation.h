/* Queue 3 BO_MAP. Reserve a range only. No PTE is installed here.
 * NativeMetal's IB pool reserves the GPU read view before it asks for
 * a CPU token. Keep that view read-only through retirement. */
#pragma once
namespace manet69 {
enum { Read=1, ReadWrite=3 };
inline bool reserve(uint64_t queue, uint64_t handle, unsigned bytes, uint64_t current,
                    bool imported, unsigned token, unsigned lookups,
                    const uint64_t in[4], uint32_t &mode) {
    mode=0;
    if(!in || queue!=3 || current || !handle || in[0]!=handle || !z18_range(in[1],bytes) ||
       in[3]!=2 || (in[2]!=Read && in[2]!=ReadWrite))return false;
    if(imported){
        if(token || lookups || bytes!=Z18_PAYLOAD)return false;
    }else if(in[2]==ReadWrite){
        if(!token || !lookups)return false;
    }else if(!token && lookups)return false;
    mode=(uint32_t)in[2];
    return true;
}
inline bool usable(unsigned mode,bool write,bool imported,unsigned token,unsigned lookups) {
    if(mode!=ReadWrite && (write || mode!=Read))return false;
    return imported ? !token && !lookups : token && lookups;
}
}
