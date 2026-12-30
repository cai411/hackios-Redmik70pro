from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text()
s=s[s.index('static unsigned v_requested'):]
s='''static unsigned direct_case,submits;
static void c1_emulate(volatile uint32_t *gx,volatile uint32_t *ptr,uint32_t *ring,unsigned pos,unsigned f){
    assert(pos==(f==1?15u:f==2?24u:78u));
    assert(gx[0x807]==pos && gx[0x808]==1 && gx[0x830]==0x61000000 && !gx[0xb70]);
    assert(ring[pos-1]==f && ring[pos-3]==0x61048004 && ring[pos-4]==0x8000031);
    assert(++submits==f);
    gx[0x806]=pos;ptr[0]=pos;
    if(direct_case!=f)ptr[1]=f;
    if(f==2){
        assert(ring[16]==0x61049000 && ring[18]==0xa7500001);
        if(direct_case!=4)ptr[1024]=ring[18];
        if(direct_case==5)ptr[1025]=1;
    }
    if(f==3){
        assert(ring[51]==0x61049400 && ring[65]==0x7003f);
        for(unsigned i=256;i<768;i++)ptr[1024+i]=0xff398039;
        if(direct_case==6)ptr[1280]=0;
        if(direct_case==7)ptr[1024+768]=1;
    }
}
'''+s
s=s[:s.index('        if(v==1 && f_bells==12)')]+s[s.index('        if(v==(1u<<30))'):]
s=s.replace('f_bells==12 && !v_requested && h[28]==80','f_bells==6 && !v_requested && h[28]==24')
s=s[:s.index('        if(f_bells>=6)')]+'''        if(f_bells>=3){
            unsigned tx=216+4*(f_bells-3),rx=4*f_bells;
            unsigned hdr=f_bells==3?0x40020e:f_bells==4?0x50010a:0x60041e;
            assert(f_bells<=5 && h[16]==tx && h[17]==tx+4 && h[28]==rx && h[29]==rx);
            assert(h[212+tx]==hdr);
            h[16]=tx+4;h[1236+rx]=0x10300|(hdr&255);
            h[1237+rx]=hdr;h[1238+rx]=direct_case==f_bells+5;
            h[29]=rx+4;f_bells++;
            return;
        }
'''+s[s.index('        if(f_bells){'):]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('for(f_inj=0;f_inj<=83;f_inj++){','for(direct_case=0;direct_case<=10;direct_case++){\n        f_inj=0;submits=0;')
s=s[:s.index('        c53_bound=false;')]+'''        c53_bound=false;
        c53_result=(uint32_t *)(y5_base+44*4096);
        f5_execute(&a,v);
        f5_finish(&a);
        assert(a.reset && !a.removed && !a.drained);
        if(direct_case>=8)assert(!submits && !v_requested);
        else{
            assert(submits==(direct_case==1?1u:(direct_case==2 || direct_case==4 || direct_case==5)?2u:3u));
            assert(c53_bound && v_release && gx[0x808]==3 && !s[0xc04/4] && s[0x804/4]==0x80000001);
            assert(y5_check());
        }
'''+s[s.index('        w->latched=0;masked=mask_before;'):]
p.write_text(s.replace('c53: 84','c1: 11'))
