from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text()
i=s.index('    if(f==6)assert')
s=s[:i]+'''    if(f==5 || f==6){
        if(direct_case==50)assert(gx[0x3cc0]==1 && gx[0x3cc2]==0x55);
        else if(direct_case==49)assert(gx[0x3cc0]==15 && gx[0x3cc2]==0x55);
        else assert(gx[0x3cc0]==15 && gx[0x3cc2]==0x17164e4f);
        assert(ring[704]==0x702c0001 && ring[705]==3 && ring[706]==0x70268000);
        assert(ring[707]==0x70108003 && !ring[710]);
        if(direct_case==54 || (direct_case==55 && f==6))gx[0x201]|=1u<<28;
    }
'''+s[i:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=53','direct_case<=55').replace('direct_case==53?26u:', 'direct_case==54?5u:direct_case==55?6u:direct_case==53?26u:')
p.write_text(s.replace('c8: 54','c9: 56'))
