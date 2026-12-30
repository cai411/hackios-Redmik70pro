from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s=p.read_text()
edit('    assert(r==bank_words+0x2020/4', '''    if(r==bank_words+8 || r==bank_words+10){
        assert(!bank_words[0] && s[0xc00/4]==0x20000 && !s[0x800/4]);
        memcpy((void *)r,&v,8);return;
    }
    assert(r==bank_words+0x2020/4''')
edit('        if(v==(1u<<30)){','''        if(v==1 && f_bells==12){
            unsigned tx=h[16],rx=h[28];
            assert(v_requested && !v_release && bank_words[0]==0x27 && s[0x800/4]==0x80000000 && !s[0xc00/4]);
            assert(h[29]==rx && c53_sends<2);
            const uint32_t *cmd=h+212+tx;
            if(!c53_sends){
                assert(tx==284 && rx==80 && cmd[0]==0xd00b83 && cmd[4]==0x94b && cmd[8]==0x61030000);
                assert(h[17]==296 && cmd[11]==0xfafafafa);
            }else{
                assert(tx==296 && rx==84 && cmd[0]==0xe00883 && cmd[2]==0x61031040 && !cmd[3] && h[17]==304);
                if(f_inj!=82)memcpy(c53_page+16,cmd+4,16);
                if(f_inj==83)c53_page[20]=1;
            }
            c53_sends++;
            h[16]=h[17];h[1236+rx]=0x10383;h[1237+rx]=cmd[0]^(f_inj==80);
            h[1238+rx]=f_inj==81;h[29]=rx+4;return;
        }
        if(v==(1u<<30)){''')
p.write_text('static unsigned c53_sends;static uint32_t *c53_page;\n'+s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
edit('static uint32_t gx[4096];','static uint32_t gx[65536];')
edit('f_inj<=79;', 'f_inj<=83;')
edit('        f5_execute(&a,v);','''        memset(gx,0,sizeof(gx));
        gx[GEN7_RBBM_CGC_P2S_STATUS]=1;
        c53_bound=false;c53_sends=0;
        c53_page=(uint32_t *)(y5_base+35*4096);c53_result=c53_page;
        f5_execute(&a,v);
        if(!f_inj || f_inj>=80){
            assert(c53_sends==((f_inj==80 || f_inj==81)?1:2));
            assert(c53_bank(&a,0x27) && gx[0x830]==0x61000000 && gx[0xb70]==0x61020000);
            assert((c53_page[16]==0x534d3836)==(!f_inj || f_inj==83));
            assert(c53_page[20]==(f_inj==83));
            assert(v_release && c53_bound);
        }''')
edit('bank_words[0]==0x3ffde71e && y5_check()', 'bank_words[0]==0x27 && y5_check()')
edit('h[28]==80 && h[29]==80','h[28]==(c53_sends && f_inj!=80 && f_inj!=81?88:80) && h[29]==80+4*c53_sends')
edit('b5v: 80','c53: 84')
p.write_text(s)
