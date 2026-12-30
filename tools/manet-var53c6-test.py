from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('1120u:1157u','1120u:f==11?1157u:f==12?1216u:f==13?1280u:1289u')
s=s.replace('direct_case!=f+10','direct_case!=(f>=12?f+12:f+10)')
at=s.index('    if(f==6)assert')
s=s[:at]+'''    if(f>=12){
        assert(gx[0x8e12]==28 && gx[0x8e14]==40);
        if(f==12)assert(ring[1184]==0x61049400);
        if(f>=13){
            unsigned *p=ring+(f==13?1216:4100);
            assert(p[1]==1 && p[3]==1 && !p[5] && p[31]==0x61049400);
            assert(p[45]==0x7003f && p[46]==0x70268000 && p[47]==0x702c0001 && p[48]==3);
            assert(p[24]==(f==13?0x48u:0x72u));
        }
        if(f==14){
            assert(ring[1281]==0x61044000 && ring[1283]==67 && ring[4162]==0x6b02);
            ptr[128]=ring[4099];if(direct_case!=27)ptr[129]=ring[4162];
        }
        for(unsigned i=0;i<512;i++)ptr[1280+i]=f==12?0xff398039:f==13?0xff489d48:0xff72e372;
        if(direct_case==28 && f==13)ptr[1792]=1;
    }
'''+s[at:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=23','direct_case<=28').replace('direct_case==22?9u:', 'direct_case==28?13u:direct_case==27?14u:direct_case>=24?direct_case-12:direct_case==22?9u:').replace('==7?5u:11u','==7?5u:14u')
s=s.replace('        f5_execute(&a,v);','        gx[0x8e12]=7;\n        f5_execute(&a,v);\n        assert(gx[0x8e12]==7);')
p.write_text(s.replace('c5: 24','c6: 29'))
