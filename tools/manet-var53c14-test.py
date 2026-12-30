from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c13-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('    assert(pos<=8192);','''    bool draw=f>=6 && !(f&1);
    assert(pos<8192);
    if(draw){
        unsigned i=(f-6)/2;
        assert(pos==(i<27?382+283*i:283*(i-27))+182);
        if(i==27){
            assert(gx[0x806]==8023 && (ring[8023]&0x7fff)==168 && ((ring[8023]>>16)&127)==16);
            for(unsigned j=8024;j<8192;j++)assert(!ring[j]);
        }
    }''')
s=s.replace('gx[0x807]==pos','gx[0x807]==pos+(draw?101:0)').replace('ring[pos-3]==0x61048004','ring[pos-3]==(draw?0x61048304:0x61048004)').replace('ptr[1]=f;','ptr[draw?193:1]=f;')
s=s.replace('if(direct_case==44)gx[0x201]=1;', '''if(direct_case==44)gx[0x201]=1;
        if(direct_case==62 && f==59)gx[0x802]=0;
        if(direct_case==63 && f==61)ptr[193]=0;
        if(direct_case==64 && f==69)dst13[0]^=1;''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=61','direct_case<=64').replace('e==0 || e==61?37:', 'e==62?59:e==63?61:e==64?69:e==0 || e==61?69:')
p.write_text(s.replace('c13: 62','c14: 65'))
