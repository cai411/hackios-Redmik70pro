from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('if(f>=22){','if(f>=22 && f<=28){').replace('2633u+64u*(f-24)','f<=28?2633u+64u*(f-24):f==29?2896u:f==30?2905u:2905u+64u*(f-30)')
i=s.index('static void c1_emulate')
s=s[:i]+'''static uint8_t c9a_mock_page[4096];
static unsigned commands;
static bool c9a_mock_call(unsigned cmd,unsigned args,uint64_t x,uint64_t y){
    commands=10*commands+cmd;
    if(cmd==1){assert(args==0x82 && x==0x86000000 && !y);return direct_case!=57;}
    if(cmd==2){assert(args==3 && x==0x9b09a000 && y==4096);return direct_case!=58;}
    assert(args==1 && !x && !y);
    if(cmd==5){
        assert(c9a_mock_page[0]!=0xcc);
        for(unsigned i=1072;i<4096;i++)assert(c9a_mock_page[i]==0xcc);
        return direct_case!=59;
    }
    assert(cmd==6);
    return direct_case!=61;
}
'''+s[i:]
i=s.index('    if(f==16){')
s=s[:i]+'''    if((f==26 || f==28) && direct_case>=56)for(unsigned i=0;i<512;i++)ptr[1280+i]=0x5a000000+i;
    if(f>=29)assert(commands==125);
    if(f==29)assert(ring[2889]==0x70e60001 && !ring[2890]);
    if(f==30){
        assert(ring[2897]==0x61048300 && !ring[2898]);
        if(direct_case!=60)ptr[192]=ring[2899];
    }
    if(f>=31){
        unsigned *p=ring+pos-64;
        assert(p[31]==0x61049400 && p[47]==(f==31?0x70100001u:0x702c0001u));
        if(f>31 && direct_case!=63)for(unsigned i=0;i<512;i++)ptr[1280+i]=0xff000000|(p[24]<<16)|(p[25]<<8)|p[26];
        if(f==32 && direct_case==62)ptr[1792]=1;
    }
'''+s[i:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=55','direct_case<=63').replace('direct_case==54?5u:', 'direct_case==62?32u:direct_case==60?30u:(direct_case==56 || direct_case>=61)?33u:direct_case==54?5u:')
s=s.replace('f5_execute(&a,v);','''commands=0;c9a_owned=false;
        memset(c9a_mock_page,0xcc,sizeof(c9a_mock_page));
        (void)c9a_meta;
        f5_execute(&a,v);
        if(direct_case>=56)fprintf(stderr,"case %u cmd %u submits %u\\n",direct_case,commands,submits);
        assert(commands==(direct_case<56?0u:direct_case==57?1u:direct_case==58?126u:1256u));
        assert(c9a_owned==(direct_case==61));''')
p.write_text(s.replace('c9: 56','c9a: 64'))
