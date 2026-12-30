/* Manet's private ABI v2 staging client. No hardware command entry point. */
#pragma once
#include "NativeAdrenoABI.h"

namespace manet17 {
constexpr uint32_t chip_id = 0x43051401;
constexpr uint64_t start = 1ull << 32;
constexpr uint64_t span = 2u << 20;
constexpr uint64_t max_bo = 256u << 10;

static inline bool compatible(const NativeAdrenoAbiParams &p,const NativeAdrenoAbiDeviceInfo &d)
{
   return p.abi_version == 2 && p.input_bits == 39 && p.output_bits == 36 &&
          !p.flags && p.max_bo_bytes == max_bo && d.chip_id == chip_id &&
          d.gmem_bytes == 0x300000 && d.gmem_base == 0x1000000 &&
          d.va_start == start && d.va_size == span && d.ubwc_version == 4 &&
          !d.flags && !d.reserved;
}

static inline bool permitted(uint32_t method, size_t in, size_t out)
{
   switch (method) {
   case NativeAdrenoMethodQuery:         return !in && out == 24;
   case NativeAdrenoMethodGetDeviceInfo: return !in && out == 64;
   case NativeAdrenoMethodCreateQueue:   return in == 8 && out == 8;
   case NativeAdrenoMethodCloseQueue:    return in == 8 && !out;
   case NativeAdrenoMethodGetStatus:     return !in && out == 16;
   case NativeAdrenoMethodBoAlloc:       return in == 16 && out == 8;
   case NativeAdrenoMethodBoCpuMap:      return in == 8 && out == 16;
   case NativeAdrenoMethodBoMap:         return in == 32 && out == 8;
   case NativeAdrenoMethodBoCpuUnmap:    return in == 16 && !out;
   case NativeAdrenoMethodBoFree:        return in == 8 && !out;
   default: return false;
   }
}

static inline bool fits(uint64_t va, uint64_t size)
{
   return size && size <= max_bo && !((va | size) & 4095) &&
          va >= start && va - start <= span - size;
}

/* The driver stages a mapping only after the owner has looked up the CPU
 * descriptor. The pair stays alive until darwin_release_native(). Only the
 * kernel's unpublished, private staging table is used here. */
template<class IO>
static bool stage(IO &io, uint64_t handle, uint64_t va, uint64_t size,
                  void **mapping, uint32_t *token)
{
   *mapping = nullptr;
   *token = 0;
   if (!handle || handle > UINT32_MAX || !fits(va,size))
      return false;
   NativeAdrenoAbiBoCpuMap cpu = {handle};
   NativeAdrenoAbiBoCpuMapReply lease = {};
   if (!io.request(NativeAdrenoMethodBoCpuMap, cpu, lease) || !lease.token)
      return false;
   void *ptr = nullptr;
   uint64_t length = 0;
   if (!lease.reserved && lease.bytes == size &&
       io.map(lease.token, ptr, length) && ptr && length >= size &&
       length <= ((size + 16383) & ~16383ull)) {
      NativeAdrenoAbiBoMap map = {handle, va, 3, 0, 2, 0};
      NativeAdrenoAbiBoMapReply reply = {};
      if (io.request(NativeAdrenoMethodBoMap,map,reply) && reply.iova == va) {
         *mapping = ptr;
         *token = lease.token;
         return true;
      }
   }
   if (ptr)
      io.unmap(lease.token,ptr);
   io.cancel(handle,lease.token);
   return false;
}
} // namespace manet17
