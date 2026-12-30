static unsigned f_inj,f_released,f_bells,f_sync;
static uint32_t f_bus[2];
static void f5_mock_root(volatile uint32_t *r,uint64_t v)
{
    assert(r==bank_words+0x2020/4 || r==bank_words+0x2028/4);
    assert(g[0x16000/4]==1 && !bank_words[0x2000/4] && s[0xc14/4]==0x20000);
    if(f_inj==1 && v && r==bank_words+0x2020/4)return;
    if(f_inj==2 && v && r==bank_words+0x2028/4)return;
    if(f_inj==15 && !v)return;
    memcpy((void *)r,&v,8);
}
static void f5_mock(volatile uint32_t *r,uint32_t v)
{
    volatile uint32_t *c=bank_words+0x2000/4;
    if(r==c && v)assert(v==0x27 && f_sync==1 && g[0x16000/4]);
    if(r==s+0xc14/4 && v==2)assert(c[0]==0x27 && s[0x814/4]==0x80000005);
    if(r==c+0x7f0/4){
        assert(!c[0] && c[0x610/4]==2 && s[0xc14/4]==0x20000);
        ++f_sync;
        c[0x7f4/4]=(f_inj==3 || (f_inj==16 && f_sync==2));
    }
    if(r==f_bus){
        if(f_inj!=6 && !(f_inj==13 && v==1) && !(f_inj==14 && v==3))f_bus[1]=v;
    }
    if(r==g+0x16000/4 && !v){
        assert(c[0]==0x27 && s[0xc14/4]==2 && !f_bus[0] && !f_bus[1]);
        assert(!memcmp(g+0x5000/4,(void *)manet_pool.mem[16],476));
        assert(g[0x16614/4]==0x60020000 && g[0x16610/4]==1);
        ++f_released;
        if(f_inj!=7)g[0x16070/4]=0x100;
        if(f_inj==8)c[0x58/4]|=2;
        if(f_inj==17)interrupt_fn(irq_cookie,711);
    }
    if(r==g+0x16000/4 && v==1 && f_inj==12)return;
    if(r==g+0x16618/4 && v==1 && f_inj!=9)g[0x16600/4]=1;
    if(r==g+0x16650/4){
        uint32_t *h=(uint32_t *)manet_pool.mem[7];
        assert(f_released && h[17]==4 && h[212]==0x10030c && h[213]==125 &&
               h[214]==0 && h[215]==0xfafafafa && g[0x16600/4]==1);
        ++f_bells;
        if(f_inj!=10){
            h[16]=4;h[1236]=0x1040c;h[1237]=f_inj==11 ? 1 : h[212];
            h[1238]=47;h[1239]=f_inj==18;h[29]=f_inj==19?1024:4;
        }
    }
    if(f_inj==5 && r==g+0x16614/4)return;
    if(f_inj==20 && r==s+0x814/4 && !v)return;
    *r=v;
}
