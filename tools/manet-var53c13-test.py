from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c12-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('pos<=4096','pos<=8192').replace('pos==172','pos==382').replace('y<2;y++','y<32;y++').replace('0x61048400','0x61082000').replace('b<2);','b<32);')
s=s.replace('    if(f==5){','    volatile uint32_t *src13=ptr+2048+2*28672;\n    if(f==5){')
s=s.replace('ptr[256+832','src13[832').replace('ptr[1280]=0','src13[0]=0').replace('ptr[1791]^=1','src13[26500]^=1')
a=s.index('        unsigned *p=ring+pos-11;')
b=s.index('        if(direct_case==44)',a)
s=s[:a]+'''        unsigned slot=((f-7)/2)&1;
        volatile uint32_t *dst13=ptr+2048+slot*28672;
        for(unsigned j=0;j<16;j++){
            unsigned *p=ring+pos-101+6*j;
            assert(p[1]==1664 && p[2]==0x61082000+6656*j && !p[3]);
            assert(p[4]==0x6104a000+114688*slot+6656*j && !p[5]);
            for(unsigned i=0;i<1664;i++)dst13[1664*j+i]=src13[1664*j+i];
        }
        if(direct_case>=27 && direct_case<=42 && f==7+2*(direct_case-27))dst13[26620]^=1;
        if(direct_case==43)dst13[26624]=1;
'''+s[b:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
p.write_text(p.read_text().replace('c12: 62','c13: 62'))
