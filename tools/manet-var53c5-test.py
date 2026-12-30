from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('726u:900u','726u:f==7?900u:f==8?937u:f==9?946u:f==10?1120u:1157u')
at=s.index('    if(f==6)assert')
s=s[:at]+'''    if(f==8 || f==11){
        unsigned start=f==8?900:1120;
        for(unsigned i=0;i<8;i++){
            assert(ring[start+4*i+2]==0x61048000+4*((f==8?64:96)+i));
            assert(ring[start+4*i+3]==0);
        }
        assert(ring[start+13]==0x8c18);
    }
    if(f==9){
        assert(((ring[937]>>8)&0x7ffff)==0x50e && ring[938]==1);
        gx[0x50f]=direct_case==22?0:1;
    }
    if(f==10){
        assert(ring[947]==0x88000001 && ring[1088]==0x61049400 && ring[1081]==0x61);
        for(unsigned i=0;i<512;i++)ptr[1280+i]=0xff61ca61;
        if(direct_case==23)ptr[1792]=1;
    }
'''+s[at:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=17','direct_case<=23').replace('direct_case>10?', 'direct_case==22?9u:direct_case==23?10u:direct_case>10?').replace('==7?5u:7u','==7?5u:11u')
p.write_text(s.replace('c4: 18','c5: 24'))
