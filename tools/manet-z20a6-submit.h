// Adapted from UniXNU/NativeMetal rust/backend-xnu-adreno/src/lib.rs
// (try_submit_manifest_flex), see ref/NativeMetal-z6/LICENSE.
// Copyright (c) 2026, UniXNU contributors. All rights reserved.
// SPDX-License-Identifier: BSD-2-Clause-Patent
#pragma once
#include <string.h>
#include "NativeAdrenoABI.h"
#include "manet-z18-layout.h"

namespace manet26 {
// As in K80 build-zorn-native-metal-r3.py, never use manifests on ABI v1.
constexpr unsigned flags = NativeAdrenoParamsHostImport |
    NativeAdrenoParamsSubmitManifest | NativeAdrenoParamsSubmitManifestFlex;
inline bool supported(const NativeAdrenoAbiParams &p) {
    return p.abi_version == 2 && p.flags == flags;
}
using Header = NativeAdrenoAbiSubmitManifestFlexHdr;
using IB = NativeAdrenoAbiSubmitBuffer;
using Access = NativeAdrenoAbiSubmitAccess;
struct Packet {
    uint32_t magic, method;
    Header h;
    unsigned char entries[24 * NativeAdrenoAbiMaxManifestFlexEntries];
};
static_assert(sizeof(Packet)==4088 && sizeof(IB)==24 && sizeof(Access)==24, "wire ABI");
inline size_t encode(Packet &w, uint32_t magic, uint64_t queue, uint64_t seq,
                     const IB *ibs, unsigned n, const Access *access, unsigned m) {
    if (queue!=3 || !seq || !ibs || !n || n>NativeAdrenoAbiMaxManifestFlexBuffers ||
        m>NativeAdrenoAbiMaxManifestFlexAccesses || n+m>NativeAdrenoAbiMaxManifestFlexEntries ||
        (m && !access)) return 0;
    for (unsigned i=0;i<n;i++) {
        const IB &b=ibs[i];
        if (!b.handle || !b.bytes || b.bytes>Z18_MAX || ((b.iova|b.bytes)&3) ||
            b.iova<Z18_BASE || b.iova-Z18_BASE>Z18_APERTURE-b.bytes) return 0;
    }
    for (unsigned i=0;i<m;i++) {
        const Access &a=access[i];
        unsigned pages=a.pages_and_flags & NativeAdrenoAccessPageCountMask;
        if (!a.handle || !(a.pages_and_flags & (NativeAdrenoAccessFlagRead|NativeAdrenoAccessFlagWrite)) ||
            !pages || pages>Z18_MAX/4096 || a.offset_pages>Z18_MAX/4096-pages) return 0;
    }
    w.magic=magic;
    w.method=NativeAdrenoMethodSubmitManifestFlex;
    w.h={n,m,NativeAdrenoManifestFlagHasManifest|NativeAdrenoManifestFlagComplete|
             NativeAdrenoManifestFlagHasCpuTags,0,queue,0,0,seq};
    memcpy(w.entries,ibs,n*sizeof(IB));
    if (m) memcpy(w.entries+n*sizeof(IB),access,m*sizeof(Access));
    return 8+sizeof(Header)+(n+m)*24;
}
template<class Call>
bool complete(const Packet &w, size_t len, Call call) {
    if (!len || len>sizeof(w) || len!=8+sizeof(Header)+
        (uint64_t(w.h.buffer_count)+w.h.access_count)*24) return false;
    NativeAdrenoAbiSubmitReply reply={};
    if (!call(&w,len,&reply,sizeof(reply)) || !reply.fence) return false;
    struct Wait { uint32_t magic, method; NativeAdrenoAbiWaitFence args; };
    const Wait wait={w.magic,NativeAdrenoMethodWaitFence,{reply.fence,5000000000ull}};
    return call(&wait,sizeof(wait),nullptr,0);
}
}
