/* Desktop-only companion to manet_y1_install for this RAM image.
 * Bind just the 24B119 row implementations checked by the offline pixel test.
 * No texture, output, caller or loader parameter selects an entry point. */
__attribute__((used)) static uintptr_t zc_cont[10];
#define ZC_CONT(LABEL,INDEX) \
    "adrp x16, _zc_cont@PAGE\nadd x16, x16, _zc_cont@PAGEOFF\n" \
    "ldr x16, [x16,#" INDEX "]\nbr x16\n" LABEL
#define ZC_INNER "ldp w8,w9,[x0,#56]\nldr w11,[x0,#52]\nldr x10,[x0]\nldr x12,[x10,#16]\n"
#define ZC_EDGE "ldr x11,[x0]\nldp w8,w14,[x0,#56]\nldr w9,[x0,#52]\nldp w10,w15,[x11,#32]\n"
__asm__(".text\n.p2align 2\n"
"_zc_ref0:\npacibsp\nsub sp,sp,#192\nstp d15,d14,[sp,#32]\nstp d13,d12,[sp,#48]\n"
ZC_CONT("_zc_ref1:\n","0") ZC_INNER
ZC_CONT("_zc_ref2:\n","8") ZC_EDGE
ZC_CONT("_zc_ref3:\n","16") ZC_INNER
ZC_CONT("_zc_ref4:\n","24") ZC_EDGE
ZC_CONT("_zc_ref5:\n","32")
/* 1.f / 255.f, independent of the location of the CA literal pool. */
"mov w8,#0x8081\nmovk w8,#0x3b80,lsl #16\nfmov s0,w8\nfmov s1,#1.0\nmov w8,#0x437f0000\n"
ZC_CONT("_zc_ref6:\n","40")
"pacibsp\nsub sp,sp,#128\nstp x29,x30,[sp,#112]\nadd x29,sp,#112\n"
ZC_CONT("_zc_ref7:\n","48")
"pacibsp\nsub sp,sp,#160\nstp x28,x27,[sp,#64]\nstp x26,x25,[sp,#80]\n"
ZC_CONT("_zc_ref8:\n","56")
"sub sp,sp,#32\nstp d9,d8,[sp,#16]\nldr w8,[x0,#8]\nlsl w9,w8,#1\n"
ZC_CONT("_zc_ref9:\n","64")
"sub sp,sp,#176\nstp d15,d14,[sp,#112]\nstp d13,d12,[sp,#128]\nstp d11,d10,[sp,#144]\n"
ZC_CONT("","72"));
#undef ZC_INNER
#undef ZC_EDGE
#undef ZC_CONT

static void zc_display_init(void){
    static const struct {uint32_t offset,size,check;} row[10]={
        {0x459bad4,0x31c,0xce3160dc},{0x459b73c,0xb4,0xba5caffa},
        {0x459b8a8,0x108,0x7a38dcf7},{0x45a0620,0xd8,0x7714a5cd},
        {0x45a07d4,0x12c,0x6a61e74d},{0x45b3760,0x12c,0x729bb214},
        {0x45b075c,0x78,0x41d7206c},
        {0x45a3258,0x1e0,0x38da7f60},{0x4598b98,0x1f8,0xcd661e1c},
        {0x4598d90,0x42c,0x7a55fc9d}
    };
    size_t bytes=0;
    const uint8_t *base=_dyld_get_shared_cache_range(&bytes);
    if(!base || bytes<0x4700000 || vm_page_size!=16384)return;
    if(*(const uint32_t *)(base+0x46fe8a0)!=0x3b808081u)return;
    for(unsigned k=0;k<10;k++){
        const uint8_t *code=base+row[k].offset;
        uint32_t h=2166136261u;
        for(unsigned j=0;j<row[k].size;j++)h=(h^code[j])*16777619u;
        if(h!=row[k].check)return;
        zc_cont[k]=(uintptr_t)code+(k==6 || k==7?16:20);
    }
    uintptr_t draws[10]={(uintptr_t)zc_draw0,(uintptr_t)zc_draw1,(uintptr_t)zc_draw2,
                       (uintptr_t)zc_draw3,(uintptr_t)zc_draw4,(uintptr_t)zc_draw5,(uintptr_t)zc_draw6,
                       (uintptr_t)zc_draw7,(uintptr_t)zc_draw8,(uintptr_t)zc_draw9};
    /* Use Y1's process-private copies, once per CA page, at constructor time. */
    static const unsigned order[10]={0,1,2,8,9,3,4,7,5,6};
    for(unsigned first=0;first<10;){
        unsigned end=first==0?5:(first==5?8:10);
        uintptr_t page=(uintptr_t)(base+row[order[first]].offset)&~0x3fffULL;
        for(unsigned i=first;i<end;i++)
            if((((uintptr_t)base+row[order[i]].offset)&~0x3fffULL)!=page)return;
        if(vm_protect(mach_task_self(),page,16384,FALSE,VM_PROT_READ|VM_PROT_WRITE|VM_PROT_COPY))return;
        for(unsigned i=first;i<end;i++){
            unsigned k=order[i];
            uint32_t *w=(uint32_t *)(base+row[k].offset+(k==6 || k==7?0:4));
            w[0]=0x58000050u;w[1]=0xd61f0200u;
            memcpy(&w[2],&draws[k],8);
            sys_icache_invalidate(w,16);
        }
        if(vm_protect(mach_task_self(),page,16384,FALSE,VM_PROT_READ|VM_PROT_EXECUTE))return;
        for(unsigned i=first;i<end;i++){
            unsigned k=order[i];
            if(k<7)zc_accept|=1u<<k;
            else zf_accept|=1u<<(k-7);
        }
        first=end;
    }
}
