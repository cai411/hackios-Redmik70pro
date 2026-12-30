/* Ticket 4 only. Mirror the validated z18 table layout, with separate,
 * read-only texture mappings, a private render target and unmapped gaps.
 * Keep the memory wired for the lifetime of the boot like y5_base. */
enum {
    D30_LAYER_BYTES=D30_P*4*D30_H,
    D30_OUT_BYTES=D30_X*4*D30_Y,
    D30_TABLE_BYTES=36*4096,
    D30_ALLOC_BYTES=D30_TABLE_BYTES+D30_MAX*D30_LAYER_BYTES+D30_OUT_BYTES+16384
};
#define D30_IOVA(i) (0x100004000ULL+((uint64_t)(i)<<23))
_Static_assert(D30_LAYER_BYTES%16384==0 && D30_OUT_BYTES%16384==0,"page alignment");
static vm_offset_t d30_mem;
static uint32_t *d30_src(unsigned i){
    return (uint32_t *)(d30_mem+D30_TABLE_BYTES+i*D30_LAYER_BYTES);
}
static uint32_t *d30_dst(void){return d30_src(D30_MAX);}
static bool d30_map(void){
    uint64_t *root=(uint64_t *)y5_base;
    if(!root || root[4] || z11_branch || z11_fence || d30_mem || !y5_check())return false;
    if(kmem_alloc(kernel_map,&d30_mem,D30_ALLOC_BYTES,KMA_KOBJECT|KMA_ZERO|KMA_DATA,
        VM_KERN_MEMORY_IOKIT)!=KERN_SUCCESS || !d30_mem || (d30_mem&16383))return false;
    uint64_t *tables=(uint64_t *)d30_mem;
    uint64_t l2=kvtophys(d30_mem);
    if(!l2 || (l2&16383) || l2>>36)return false;
    for(unsigned i=0;i<=D30_MAX;i++){
        unsigned bytes=i==D30_MAX?D30_OUT_BYTES+16384:D30_LAYER_BYTES;
        for(unsigned j=0;j<bytes;j+=4096){
            unsigned index=(unsigned)((D30_IOVA(i)-0x100000000ULL+j)/4096);
            unsigned block=index/512;
            if(block>=32 || tables[512+index])return false;
            vm_offset_t va=(vm_offset_t)d30_src(i)+j;
            uint64_t pa=kvtophys(va), leaf=kvtophys(d30_mem+(block+1)*4096);
            if(!pa || !leaf || ((pa|leaf)&4095) || (pa|leaf)>>36 ||
               kvtophys(va+4095)!=pa+4095 || (tables[block] && tables[block]!=(leaf|3)))return false;
            tables[block]=leaf|3;
            tables[512+index]=pa|(i==D30_MAX?0xe43ULL:0xec3ULL)|(3ULL<<53);
        }
    }
    for(unsigned k=0;k<4096;k++)d30_dst()[D30_X*D30_Y+k]=0x306ead00u+k;
    FlushPoC_DcacheRegion(d30_mem,D30_ALLOC_BYTES);
    b53_fence(NULL);
    z11_branch=l2|3;
    root[4]=z11_branch;
    FlushPoC_DcacheRegion(y5_base,4096);
    b53_fence(NULL);
    return true;
}
static void d30_unmap(void){
    uint64_t *root=(uint64_t *)y5_base;
    if(!z11_branch || root[4]!=z11_branch || !y5_check())
        panic("manet-d30: unexpected table after drain");
    root[4]=0;
    FlushPoC_DcacheRegion(y5_base,4096);
    b53_fence(NULL);
    z11_branch=0;
    if(!y5_check())panic("manet-d30: root integrity");
}
