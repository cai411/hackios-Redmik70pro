from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text()
k='            c20_first=c20_latest=c20_ready=c20_claimed=0;'
assert s.count(k)==1
s=s.replace(k,k+'''
            c24a_signal=0;
            manet_c24a_prepare();
            assert(!c24a_signal && !c24a_wait_pair(&c19.device) && c24a_missed);''')
s=s.replace('            static unsigned image[32][840];','''            manet_c24a_prepare();
            manet_c24a_prepare();
            assert(c24a_signal==1);
            static unsigned image[32][840];''')
p.write_text(s.replace('c24: 95','c24a: 95'))
