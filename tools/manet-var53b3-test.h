#define KERN_SUCCESS 0
static unsigned gic[4096],active,masked,stores;
static void (*interrupt_fn)(void *,uint32_t);
static void *irq_cookie;
static void gic_v3_spi_mask(unsigned id){
    assert(id==705 || id==711);
    masked++;
}
static int gic_v3_spi_attach(unsigned id,bool edge,void (*fn)(void *,uint32_t),void *cookie){
    assert(!edge && id==(active ? 711 : 705));
    if((scenario==21 && id==705) || (scenario==22 && id==711))return -1;
    interrupt_fn=fn;irq_cookie=cookie;
    active++;
    if(scenario==23)fn(cookie,id);
    return 0;
}
static void gic_v3_spi_detach(unsigned id){
    assert(active && id==(active==2 ? 711 : 705));
    if(scenario==29)interrupt_fn(irq_cookie,id);
    active--;
}
static void b3_mock_store(volatile uint32_t *p,uint32_t v){
    assert(p==s+0x814/4 && active==2 && s[0xc14/4]==0x20000);
    assert(g[0x16000/4]==1 && !(bank_words[0x2000/4]&1));
    assert(stores<2 && v==(stores ? 0 : 0x80000005u));
    stores++;
    if(scenario==24 || (scenario==25 && stores==2)) return;
    *p=v;
    if(stores!=1) return;
    if(scenario==26)interrupt_fn(irq_cookie,705);
    if(scenario==27)interrupt_fn(irq_cookie,711);
    if(scenario==28)bank_words[0x2058/4]=2;
    if(scenario==30)*p=0x80000007;
    if(scenario==31)s[0xc14/4]=3;
    if(scenario==32)g[0x16000/4]=0;
    if(scenario==33)bank_words[0x2020/4]^=4096;
    if(scenario==34)gic[0x200/4+705/32]=1u<<(705%32);
}
static vm_offset_t b3_special_map(uint64_t addr,size_t bytes,unsigned flags){
    if(addr!=0x17100000)return ml_io_map_unmappable(addr,bytes,flags);
    assert(bytes==16384 && flags==VM_WIMG_IO);
    memset(gic,0,sizeof(gic));
    if(scenario==19)return 0;
    if(scenario==20)gic[0x100/4+711/32]=1u<<(711%32);
    aliases++;
    return (uintptr_t)gic;
}
static void b3_special_unmap(vm_offset_t addr,size_t bytes){
    if(addr!=(uintptr_t)gic){ml_io_unmap(addr,bytes);return;}
    assert(!active && aliases==2 && bytes==16384);
    aliases--;
}
#define ml_io_map_unmappable b3_special_map
#define ml_io_unmap b3_special_unmap
static void b3_verify(void){
    assert(!active && !aliases);
    if(scenario==0 || scenario>=19)assert(queries==1);
    if(scenario==0)assert(stores==2 && !s[0x814/4]);
    if(scenario>=1 && scenario<=23)assert(!stores);
    if(scenario==30)assert(stores==1 && s[0x814/4]==0x80000007);
    if(scenario==31 || scenario==32)assert(stores==1);
    if(scenario==26 || scenario==27 || scenario==28)assert(stores==2 && !s[0x814/4]);
    if(scenario==23 || scenario==26 || scenario==27 || scenario==29)assert(masked);
    masked=stores=0;
}
