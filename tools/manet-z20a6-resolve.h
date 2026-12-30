// Resolve a copied Method 21 message against the queue owner's pinned slots.
// No command execution or device access. Call under the client lock.
#pragma once
#include <manet-z20a6-submit.h>
namespace manet26 {
struct Slot {
    uint64_t handle, va, bytes, backingBytes;
    bool surface;
};
struct Plan {
    uint32_t commands, reads, writes;
    uint64_t seq;
};
inline bool resolve(const void *wire, size_t bytes, const Slot *slots,
                    unsigned count, uint64_t previous, Plan &out) {
    static_assert(Z18_SLOTS<=32,"slot bitset");
    out={};
    if (!slots || !count || count>Z18_SLOTS || !wire ||
        bytes<8+sizeof(Header) || bytes>sizeof(Packet)) return false;
    const auto *p=static_cast<const unsigned char *>(wire);
    uint32_t prefix[2];
    Header h;
    memcpy(prefix,p,8);
    memcpy(&h,p+8,sizeof(h));
    p+=8+sizeof(h);
    if (prefix[0]!=0x4e544e4c || prefix[1]!=NativeAdrenoMethodSubmitManifestFlex ||
        h.queue!=3 || h.reserved || h.wait_fence || h.wait_timeout_ns ||
        h.manifest_seq<=previous || h.manifest_flags!=7 || !h.buffer_count ||
        h.buffer_count>NativeAdrenoAbiMaxManifestFlexBuffers ||
        h.access_count>NativeAdrenoAbiMaxManifestFlexAccesses ||
        bytes!=8+sizeof(h)+24*(h.buffer_count+h.access_count)) return false;
    for (unsigned i=0;i<count;i++) {
        const Slot &s=slots[i];
        if (!s.handle || !z18_range(s.va,s.bytes) ||
            (s.surface && s.bytes!=Z18_PAYLOAD) ||
            s.backingBytes<s.bytes+(s.surface?16384u:0u)) return false;
        for (unsigned j=0;j<i;j++)
            if (s.handle==slots[j].handle || z18_conflict(s.va,s.bytes,slots[j].va,slots[j].bytes))
                return false;
    }
    Plan plan={0,0,0,h.manifest_seq};
    for (unsigned i=0;i<h.buffer_count;i++,p+=24) {
        IB b;
        memcpy(&b,p,sizeof(b));
        unsigned j=0;
        while (j<count && slots[j].handle!=b.handle) ++j;
        if (j==count || slots[j].surface || !b.bytes || ((b.iova|b.bytes)&3) ||
            b.iova<slots[j].va || b.bytes>slots[j].bytes ||
            b.iova-slots[j].va>slots[j].bytes-b.bytes) return false;
        plan.commands|=1u<<j;
    }
    for (unsigned i=0;i<h.access_count;i++,p+=24) {
        Access a;
        memcpy(&a,p,sizeof(a));
        unsigned j=0;
        while (j<count && slots[j].handle!=a.handle) ++j;
        uint32_t n=a.pages_and_flags & NativeAdrenoAccessPageCountMask;
        if (j==count || !n || n>slots[j].bytes/4096 ||
            a.offset_pages>slots[j].bytes/4096-n ||
            !(a.pages_and_flags & (NativeAdrenoAccessFlagRead|NativeAdrenoAccessFlagWrite)))
            return false;
        if (a.pages_and_flags & NativeAdrenoAccessFlagRead) plan.reads|=1u<<j;
        if (a.pages_and_flags & NativeAdrenoAccessFlagWrite) plan.writes|=1u<<j;
    }
    if (plan.writes & plan.commands) return false;
    out=plan;
    return true;
}
}
