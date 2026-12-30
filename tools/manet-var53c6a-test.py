from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('1280u:1289u','1280u:f==14?1289u:f==15?1300u:f==16?1364u:1375u')
s=s.replace('f>=12?f+12:f+10','f>=15?f+14:f>=12?f+12:f+10').replace('if(f>=12){','if(f>=12 && f<=14){').replace('gx[0x8e12]==28 && gx[0x8e14]==40','gx[0x8e1a]==10 && gx[0x8e1c]==14')
at=s.index('    if(f==6)assert')
s=s[:at]+'''    if(f==15 || f==17){
        unsigned *p=ring+(f==15?1289:1364);
        assert(p[1]==512 && p[2]==(f==15?0x61049400u:0x61048600u));
        assert(p[4]==(f==15?0x61048600u:0x61049400u));
        for(unsigned i=0;i<512;i++)ptr[(p[4]-0x61048000)/4+i]=ptr[(p[2]-0x61048000)/4+i];
        if(direct_case==32)ptr[384]=0;
    }
    if(f==16){
        assert(ring[1331]==0x61048600 && ring[1324]==0x16);
        for(unsigned i=0;i<512;i++)ptr[384+i]=0xff168516;
        if(direct_case==33)ptr[896]=1;
    }
'''+s[at:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('0x8e12','0x8e1a').replace('direct_case<=28','direct_case<=33').replace('direct_case==28?13u:', 'direct_case==33?16u:direct_case==32?15u:direct_case>=29?direct_case-14:direct_case==28?13u:').replace('==7?5u:14u','==7?5u:17u')
p.write_text(s.replace('c6: 29','c6a: 34'))
