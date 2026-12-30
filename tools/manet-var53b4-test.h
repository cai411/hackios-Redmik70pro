static unsigned n4;
static void b4_mock_write(volatile uint32_t *reg,uint32_t value){
    unsigned i=reg==bank_words+0x2038/4 ? 0 : 1;
    assert(!i || reg==bank_words+0x2004/4);
    assert(active==2 && stores==1 && s[0x814/4]==0x80000005 && s[0xc14/4]==0x20000);
    assert(g[0x16000/4]==1 && bank_words[0x2000/4]==0x3ddb671e);
    n4++;
    if(scenario==0){
        const unsigned order[]={0,1,1,0};
        const uint32_t expected[]={0xf404ff44,0x832b,0x8000,0xf40400ff};
        assert(n4<=4 && order[n4-1]==i && value==expected[n4-1]);
    }
    if(scenario>=35 && scenario<=38 && n4==scenario-34)return;
    *reg=value;
    if(scenario>=39 && scenario<=42 && n4==scenario-38)*reg^=0x10;
    if(n4==1){
        if(scenario==43)interrupt_fn(irq_cookie,711);
        if(scenario==44)bank_words[0x2058/4]=1;
        if(scenario==45)bank_words[0x2020/4]^=4096;
        if(scenario==46)bank_words[0x203c/4]^=128;
        if(scenario==47)g[0x16000/4]=0;
        if(scenario==48)s[0xc14/4]=2;
    }
}
static void b4_init(void){
    n4=0;
    bank_words[0x2038/4]=0xf40400ff;
    bank_words[0x2004/4]=0x8000;
    if(scenario==49)bank_words[0x2038/4]=0xffffffff;
    if(scenario==50)bank_words[0x2004/4]=0xffffffff;
    if(scenario==51)s[0x1808/4]=1;
    if(scenario==52)s[0x1008/4]=0x1f300;
    if(scenario==53)bank_words[0x2038/4]=0xf404ff44;
    if(scenario==54)bank_words[0x2004/4]=0x832b;
    if(scenario==55){
        bank_words[0x2038/4]=0xf404ff44;
        bank_words[0x2004/4]=0x832b;
    }
}
static void b4_verify(void){
    if(scenario==0 || scenario>=53){
        assert(n4==(scenario==0 ? 4 : scenario==55 ? 0 : 2));
        assert(bank_words[0x2038/4]==((scenario==53 || scenario==55)?0xf404ff44:0xf40400ff));
        assert(bank_words[0x2004/4]==((scenario==54 || scenario==55)?0x832b:0x8000));
    }
    if(scenario>=43 && scenario<=48)assert(n4==1);
    if(scenario>=49 && scenario<=52)assert(!n4);
    if(scenario==36)assert(n4==3 && bank_words[0x2038/4]==0xf40400ff);
}
