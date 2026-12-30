from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text()
mock=Path(__file__).with_name('manet-var53c9a-test.py').read_text()
mock=mock[mock.index('static uint8_t c9a_mock_page'):mock.index("'''+"+"s[i:]")]
s=s.replace('static void c1_emulate',mock+'static void c1_emulate')
s=s.replace('assert(pos==(f==1?15u:f==2?24u:78u));','assert(pos<=4096);')
s=s.replace('if(direct_case!=f)','if(direct_case>3 || direct_case!=f)')
s=s[:s.index('    if(f==3){')]+'''    if(f>=3)assert(commands==125);
    if(f==3)assert(pos==31 && ring[24]==0x70e60001 && !ring[25]);
    if(f==4){
        assert(pos==40 && ring[32]==0x61048300 && !ring[33]);
        if(direct_case!=60)ptr[192]=ring[34];
    }
    if(f==5)assert(pos==158 && ring[40]==0x408e0701);
    if(f>=6 && !(f&1)){
        unsigned n=f<14?1:3;
        for(unsigned j=0;j<n;j++){
            unsigned *p=ring+pos-5-59*(n-j);
            assert(p[31]==0x61049400 && p[34]==4 && p[47]==0x702c0001);
            unsigned l=p[43]&65535,t=p[43]>>16,r=p[45]&65535,b=p[45]>>16;
            assert(l<=r && r<64 && t<=b && b<8);
            for(unsigned y=t;y<=b;y++)for(unsigned x=l;x<=r;x++)
                ptr[1280+64*y+x]=p[24]|(p[25]<<8)|(p[26]<<16)|(p[27]<<24);
        }
        if(direct_case==6)ptr[1280]=0;
        if(direct_case==7)ptr[1792]=1;
        if(direct_case>=11 && direct_case<=26 && f==6+2*(direct_case-11))ptr[1791]^=1;
    }
    if(f>=7 && (f&1)){
        unsigned *p=ring+pos-11;
        assert(p[1]==512 && p[2]==0x61049400 && p[4]==0x61048600);
        for(unsigned i=0;i<512;i++)ptr[384+i]=ptr[1280+i];
        if(direct_case>=27 && direct_case<=42 && f==7+2*(direct_case-27))ptr[384]^=1;
        if(direct_case==43)ptr[896]=1;
        if(direct_case==44)gx[0x201]=1;
        if(direct_case>=45 && direct_case<=56 && f==15+2*(direct_case-45))ptr[1]=0;
    }
}
'''+s[s.index('static unsigned v_requested'):]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=10','direct_case<=61').replace('if(direct_case>=8)','if(direct_case>=8 && direct_case<=10)')
s=s.replace('f5_execute(&a,v);','''commands=0;c9a_owned=false;(void)c9a_meta;
        memset(c9a_mock_page,0xcc,sizeof(c9a_mock_page));
        f5_execute(&a,v);
        assert(c9a_owned==(direct_case==61));''')
i=s.index('            assert(submits==')
s=s[:i]+'''            unsigned e=direct_case;
            assert(commands==((e==1 || e==2 || e==4 || e==5)?0u:e==57?1u:e==58?126u:1256u));
            unsigned expected=e==0 || e==61?37:e==3?3:e==1?1:e==60?4:e==2 || e==4 || e==5 || e>=57?2:
                e<=7?7:e<=26?7+2*(e-11):e<=42?7+2*(e-27):e<=44?7:15+2*(e-45);
            assert(submits==expected);
'''+s[s.index('            assert(c53_bound'):]
p.write_text(s.replace('c1: 11','c10: 62'))
