#pragma once
#include <stdint.h>
#include <manet-z18-layout.h>

// Only valid for the synchronous no-copy constructor. The caller retains
// the surface through construction and releaseSurface owns the next retain.
struct ManetPixels {
    const void *base;
    uint64_t length;
    uint32_t sid;
    bool accepts(const void *p, uint64_t n) const {
        return sid && p && p == base && !((uintptr_t)p & 16383) &&
               n == length && n == Z18_PAYLOAD;
    }
};
