from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('24u:78u','24u:f==3?544u:f==4?662u:f==5?716u:f==6?726u:900u')
s=s.replace('if(direct_case!=f)','if((f>3 || direct_case!=f) && direct_case!=f+10)')
lo=s.index('    if(f==3){')
hi=s.index('\n}',lo)
s=s[:lo]+'''    if(f==3){
        assert(ring[25]==0x61049400 && ring[26]==0 && (ring[24]&32767)==514);
        for(unsigned i=0;i<512;i++){
            assert(ring[27+i]==0x5a000000+i);
            ptr[1280+i]=ring[27+i];
        }
        if(direct_case==6)ptr[1281]=0;
    }
    if(f==4)assert(ring[544]==0x408e0701);
    if(f==5 || f==7){
        unsigned start=f==5?662:841;
        assert(ring[start+27]==0x61049400 && ring[start+41]==0x7003f);
        assert(ring[start+20]==(f==5?0x39u:0x27u));
        if(f==7)assert(ring[727]==0x08000001 && ring[893]==0x32);
        for(unsigned i=0;i<512;i++)ptr[1280+i]=f==5?0xff398039:0xff27b427;
        if(direct_case==7)ptr[1792]=1;
    }
    if(f==6)assert(ring[717]==0x21 && ring[719]==0x32);
'''+s[hi:]
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('direct_case<=10','direct_case<=17').replace('if(direct_case>=8)','if(direct_case>=8 && direct_case<=10)')
s=s.replace('?2u:3u','?2u:direct_case>10?direct_case-10:direct_case==6 || direct_case==3?3u:direct_case==7?5u:7u')
p.write_text(s.replace('c1: 11','c4: 18'))
