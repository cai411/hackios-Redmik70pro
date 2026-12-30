// Offline ABI comparison against UniXNU/Adreno740 NativeAdrenoABI.h.
// This checks the wire layout only. It does not enable any GPU methods.
#include <cstddef>
#include <cstdio>
#include "NativeAdrenoABI.h"
#include <manet-z17-kmd.h>

using Header = NativeAdrenoAbiSubmitManifestFlexHdr;
using Buffer = NativeAdrenoAbiSubmitBuffer;
using Access = NativeAdrenoAbiSubmitAccess;
static_assert(NativeAdrenoMethodSubmitManifestFlex == 21);
static_assert(NativeAdrenoMethodWaitFence == 6);
static_assert(NativeAdrenoMethodBoImport == 16);
static_assert(sizeof(Header) == 48 && sizeof(Buffer) == 24 && sizeof(Access) == 24);
static_assert(sizeof(NativeAdrenoAbiSubmitReply) == 8);
static_assert(offsetof(Header, buffer_count) == 0 && offsetof(Header, access_count) == 4);
static_assert(offsetof(Header, manifest_flags) == 8 && offsetof(Header, reserved) == 12);
static_assert(offsetof(Header, queue) == 16 && offsetof(Header, wait_fence) == 24);
static_assert(offsetof(Header, wait_timeout_ns) == 32 && offsetof(Header, manifest_seq) == 40);
static_assert(offsetof(Buffer, handle) == 0 && offsetof(Buffer, iova) == 8 && offsetof(Buffer, bytes) == 16);
static_assert(offsetof(Access, handle) == 0 && offsetof(Access, offset_pages) == 8);
static_assert(offsetof(Access, pages_and_flags) == 12 && offsetof(Access, cpu_tag) == 16);
static_assert(NativeAdrenoAbiMaxManifestFlexWireBytes == 4080);
static_assert(NativeAdrenoAbiMaxManifestFlexEntries == 168);
int main() {
    std::puts("ABI layout matches checked Method 21 fields");
    auto bytes = sizeof(Header) + sizeof(Buffer) + 2 * sizeof(Access);
    std::printf("Method 21 (one IB, two accesses): bytes=%zu permitted=%d\n",
                bytes, manet17::permitted(21, bytes, sizeof(NativeAdrenoAbiSubmitReply)));
    std::printf("Method 16 import: permitted=%d\n", manet17::permitted(16, 16, 8));
    return manet17::permitted(16, 16, 8) ? 0 : 1;
}
