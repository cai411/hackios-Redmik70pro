static unsigned tcm_writes;
static void b5d_mock(volatile uint32_t *r,uint32_t v){
    unsigned k=(unsigned)(r-(g+0x5000/4));
    assert(k<119 || (k>=8166 && k<8176) || (k>=8183 && k<8189));
    assert(active==2 && stores==1 && g[0x16000/4]==1 && !g[0x16618/4]);
    assert(s[0xc14/4]==0x20000 && s[0x814/4]==0x80000005);
    ++tcm_writes;
    if(scenario==100 && tcm_writes==3)return;
    *r=v;
    if(tcm_writes==5){
        if(scenario==101)g[0x16000/4]=0;
        if(scenario==102)interrupt_fn(irq_cookie,711);
        if(scenario==103)*r^=0x800;
        if(scenario==104)g[0x16600/4]=1;
        if(scenario==105)g[0x16070/4]=2;
        if(scenario==106)g[0x16618/4]=1;
        if(scenario==107)s[0x48/4]=2;
        if(scenario==108)g[0x6000/4]^=1;
    }
    if(scenario==109 && tcm_writes==136)*r^=4;
}
static void b5d_verify(void){
    if(!scenario || (scenario>=53 && scenario<=55) || scenario==100){
        assert(tcm_writes>0);
        for(unsigned i=0;i<8192;i++) assert(g[0x5000/4+i]==0xaaaaaaaa);
    }
    if(scenario>=101 && scenario<=107)assert(tcm_writes==5);
    if(scenario==108)assert(tcm_writes>=135);
    if(scenario==109)assert(tcm_writes==136);
    if(scenario>=110)assert(!tcm_writes && !stores && !n5);
    tcm_writes=0;
}
