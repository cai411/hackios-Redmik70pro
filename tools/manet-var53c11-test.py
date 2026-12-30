from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c10-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('if(f==5)assert(pos==158 && ring[40]==0x408e0701);','''if(f==5){
        assert(pos==172 && ring[40]==0x408e0701);
        for(unsigned y=0;y<2;y++){
            unsigned *p=ring+153+7*y;
            assert(p[1]==0x61048400+3328*y+3312 && !p[2]);
            for(unsigned i=0;i<4;i++)ptr[256+832*y+828+i]=p[i+3];
        }
    }''').replace('n=f<14?1:3','n=3').replace('p[31]==0x61049400 && p[34]==4','p[31]==0x61048400 && p[34]==52').replace('r<64 && t<=b && b<8','r<828 && t<=b && b<2').replace('ptr[1280+64*y+x]','ptr[256+832*y+x]').replace('ptr[1024+768]=1','ptr[1920]=1').replace('ptr[1792]=1','ptr[1920]=1')
s=s.replace('p[1]==512 && p[2]==0x61049400 && p[4]==0x61048600','p[1]==1664 && p[2]==0x61048400 && p[4]==0x6104a000')
s=s.replace('i<512;i++)ptr[384+i]=ptr[1280+i]','i<1664;i++)ptr[2048+i]=ptr[256+i]').replace('ptr[384]^=1','ptr[2048]^=1').replace('ptr[896]=1','ptr[2048+1664]=1')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
p.write_text(p.read_text().replace('c10: 62','c11: 62'))
