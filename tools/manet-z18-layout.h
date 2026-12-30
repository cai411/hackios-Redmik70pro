/* Shared geometry for a single, synchronous GPU transfer. No user packet stream. */
#pragma once
#define Z18_WIDTH 832u
#define Z18_HEIGHT 1792u
#define Z18_GUARD 16384u
#define Z18_PAYLOAD (Z18_WIDTH*Z18_HEIGHT*4u)
#define Z18_STORAGE (Z18_PAYLOAD+2u*Z18_GUARD)
#define Z18_APERTURE (32u<<20)
#define Z18_MAX (8u<<20)
#define Z18_SLOTS 32u
#define Z18_OPEN 0x5a180001u
#define Z18_COPY 0x5a180002u
#define Z18_BASE 0x100000000ULL
#define Z18_COPY_SRC (Z18_BASE+Z18_GUARD)
#define Z18_COPY_DST (Z18_COPY_SRC+Z18_MAX)
#define Z18_TABLE_BYTES 49152u
static inline int z18_range(uint64_t va,uint64_t size)
{
    return size && size<=Z18_MAX && !((va|size)&4095u) &&
           va>=Z18_BASE && va-Z18_BASE<=Z18_APERTURE-size;
}
static inline int z18_conflict(uint64_t a,uint64_t size,uint64_t b,uint64_t n)
{
    return b && a<b+n && b<a+size;
}
static inline uint32_t z18_pixel(uint32_t i)
{
    return 0xff000000u|((i*0x45d9f3bu+(i>>5))&0xffffffu);
}
static inline uint32_t z18_sentinel(uint32_t i,unsigned dest)
{
    return (dest?0x18310000u:0x18520000u)^i;
}
