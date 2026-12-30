/* Offline GMU staging check. No physical mappings, firmware execution or DMA. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uintptr_t vm_offset_t;
enum { page = 16384, granule = 4096, KERN_SUCCESS = 0 };
#define round_page(n) (((n) + page - 1) & ~(size_t)(page - 1))
#define kmem_alloc(map, addr, size, flags, tag) mock_alloc(addr, size)
#define kmem_free(map, addr, size) mock_free(addr, size)
static void a750_log(const char *format, ...) { (void)format; }
static struct { uintptr_t ptr; size_t size; unsigned base; } allocs[64];
static unsigned attempts, fail_at, live, total_pages, invalid_page;
static uint8_t file_bytes[78588];
static uint32_t tcm[8192], original[8192], reset, writes, corrupt_at;

static int mock_alloc(uintptr_t *addr, size_t size)
{
    assert(size && !(size % page) && attempts < 64);
    unsigned i = attempts++;
    if (attempts == fail_at) return 1;
    *addr = (uintptr_t)aligned_alloc(page, size);
    assert(*addr);
    memset((void *)*addr, 0, size);
    allocs[i].ptr = *addr;
    allocs[i].size = size;
    allocs[i].base = total_pages;
    total_pages += size / page;
    live++;
    return KERN_SUCCESS;
}

static void mock_free(uintptr_t addr, size_t size)
{
    for (unsigned i=0; i<attempts; ++i) {
        if (addr && addr==allocs[i].ptr) {
            assert(size==allocs[i].size);
            allocs[i].ptr=0;
            free((void *)addr);
            live--;
            return;
        }
    }
    abort();
}

/* Deliberate holes between simulated physical pages, including within a block. */
uint64_t kvtophys(uintptr_t addr)
{
    for (unsigned i=0; i<attempts; ++i) {
        uintptr_t off = addr-allocs[i].ptr;
        if (!allocs[i].ptr || off>=allocs[i].size) continue;
        unsigned index=allocs[i].base + off/page;
        if (index+1==invalid_page) return 1ULL<<36;
        return 0x100000000ULL + index*2*page + off%page;
    }
    abort();
}

const uint8_t *redwood_image_file(const char *dir,const char *name,uint64_t *size,int *disk)
{
    assert(!strcmp(dir,"fw") && !strcmp(name,"gmu_gen70900.bin"));
    *size=sizeof(file_bytes);
    *disk=0;
    return file_bytes;
}
static void a750_flush(uintptr_t addr, size_t size) { assert(addr && size); }
static uint32_t a750_rd(uintptr_t base, uint32_t off)
{
    assert(!base);
    if (off==0x16000) return reset;
    assert(off>=0x5000 && off<0xd000 && !(off%4));
    return tcm[(off-0x5000)/4];
}
static void a750_wr(uintptr_t base, uint32_t off, uint32_t value)
{
    assert(!base && reset && off>=0x5000 && off<0xd000 && !(off%4));
    tcm[(off-0x5000)/4] = value ^ (++writes==corrupt_at);
}
#include "stage.h"
#include "giulia_zap_fw.h"

/* Walk all populated entries independently, without using the loader's leaf cache. */
static uint64_t *table_at(struct a750_memory *m, uint64_t desc)
{
    for (unsigned i=0;i<m->tables;i++)
        if ((kvtophys(m->table[i])|3)==desc) return (uint64_t *)m->table[i];
    abort();
}
static void audit(struct a750_memory *m)
{
    bool seen[256]={0};
    unsigned count=0;
    uint64_t *root=(uint64_t *)m->table[0];
    for (unsigned i=0;i<512;i++) if (root[i]) {
        assert(i<4);
        uint64_t *mid=table_at(m,root[i]);
        for (unsigned j=0;j<512;j++) if (mid[j]) {
            uint64_t *leaf=table_at(m,mid[j]);
            for (unsigned k=0;k<512;k++) if (leaf[k]) {
                uint32_t va=(i<<30)|(j<<21)|(k<<12);
                uintptr_t ptr=a750_find_memory(m,va,granule);
                assert(ptr);
                uint64_t pa=kvtophys(ptr);
                assert((leaf[k]&A750_PTE_ADDR)==pa);
                assert((leaf[k]&4095)==(va<0x1000000 ? 0xe07 : 0xe03));
                unsigned slot=(pa-0x100000000ULL)/(page*2)*4+(pa%page)/granule;
                assert(slot<256 && !seen[slot]);
                seen[slot]=true;
                count++;
            }
        }
    }
    assert(count==138 && m->blocks==8 && m->fw.count==15);
    assert(total_pages==48 && m->tables==6);
    for (unsigned i=0;i<m->blocks;i++) {
        const struct a750_memblock *b=&m->block[i];
        const uint8_t *bytes=(const uint8_t *)b->memory;
        /* Only the first cached window contains external payload for this release. */
        unsigned used=b->va==0x4000 ? 77808 : 0;
        assert(used<=b->size);
        for (size_t pos=used;pos<round_page(b->size);pos++) assert(bytes[pos]==0);
    }
    uint8_t expected[sizeof(tcm)]={0};
    unsigned bytes=0;
    for (unsigned i=0;i<m->fw.count;i++) {
        struct a750_fw_block *b=&m->fw.blocks[i];
        if (!b->size) continue;
        const uint8_t *src=file_bytes+b->payload;
        if (b->address<0x4000 || b->address>=0x10004000) {
            uint32_t off=b->address<0x4000 ? b->address : b->address-0x10000000;
            assert((uint64_t)off+b->size<=sizeof(expected));
            memcpy(expected+off,src,b->size);
        } else {
            uintptr_t dst=a750_find_memory(m,b->address,b->size);
            assert(dst && !memcmp((void *)dst,src,b->size));
        }
        bytes+=b->size;
    }
    assert(!memcmp(tcm,expected,sizeof(tcm)) && bytes==78348);
    printf("blocks=%u data_bytes=%u mapped_4K=%u tables=%u total_16K=%u\n",
        m->fw.count,bytes,count,m->tables,total_pages);
}

static unsigned run(unsigned failure, unsigned bad_pa, unsigned fault)
{
    struct a750_memory m={0};
    assert(!live);
    attempts=total_pages=writes=0;
    fail_at=failure;
    invalid_page=bad_pa;
    reset=fault!=1;
    corrupt_at=fault==2 ? 8193 : 0;
    memcpy(tcm,original,sizeof(tcm));
    bool ok=a750_memory_prepare(&m);
    /* Sixth allocation is the optional leaf cache, retried on the next lookup. */
    assert(ok==((!failure || failure==6) && !bad_pa));
    if (failure==6) assert(attempts>6 && m.leaf_cache);
    if (ok) {
        bool loaded=a750_tcm_load(&m,0);
        assert(loaded==!fault);
        if (fault==1) assert(!writes);
        if (loaded) {
            printf("%s: ", failure ? "optional leaf cache retry" : "baseline");
            audit(&m);
        }
    }
    assert(a750_memory_release(&m,0));
    assert(!live && !memcmp(tcm,original,sizeof(tcm)));
    return attempts;
}
int main(int argc,char **argv)
{
    assert(argc==3);
    FILE *f=fopen(argv[1],"rb");
    assert(f && fread(file_bytes,1,sizeof(file_bytes),f)==sizeof(file_bytes));
    assert(fgetc(f)==EOF && !ferror(f));
    fclose(f);
    uint8_t zap[12088];
    struct a750_zap_image z;
    f=fopen(argv[2],"rb");
    assert(f && fread(zap,1,sizeof(zap),f)==sizeof(zap));
    assert(fgetc(f)==EOF && !ferror(f));
    fclose(f);
    assert(a750_zap_parse(&z,zap,sizeof(zap)));
    assert(z.segments==1 && z.size<=0x2000);
    printf("ZAP layout only: file=%zu header=%u segments=%u payload=%u rounded=%u metadata=%u\n",
        sizeof(zap),z.header_size,z.segments,z.segment[0].filesz,z.size,z.hash_size);
    assert(!a750_zap_parse(&z,zap,sizeof(zap)-1));
    for(unsigned i=0;i<8192;i++) original[i]=0x55550000u+i;
    unsigned n=run(0,0,0);
    for(unsigned i=1;i<=n;i++) run(i,0,0);
    run(0,1,0);
    run(0,0,1);
    run(0,0,2);
    printf("PASS: %u allocation failures, address limit, reset guard, readback failure, restore and cleanup\n",n);
}
