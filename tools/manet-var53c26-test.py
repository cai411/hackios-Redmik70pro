from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text().replace('memset(&c24,0,sizeof(c24));','memset(fifo,0,sizeof(fifo));wr=rd=phase26=drop26=0;')
a=s.index('            image[0][0]=99;')
b=s.index('            assert(c24.state==5 &&',a)
s=s[:a]+"""            for(unsigned f=5;f<=8;f++){
                image[0][0]=f;
                manet_c21_capture(f,6,px,3360);
                manet_c20_present(f,1,1,6);
            }
            assert(wr==4 && drop26==1 && c24.ref[0][0]==42);
            for(unsigned i=0;i<4;i++){
                assert(c24_take(&c19.device,1));
                assert(c24.ref[0][0]==(i?4+i:42));
                c24_release(1);
                assert(!fifo[i].state && !fifo[i].ref[0][0]);
            }
            for(unsigned f=9;f<=12;f++){
                image[0][0]=f;
                manet_c21_capture(f,6,px,3360);
                manet_c20_present(f,1,1,6);
            }
            assert(wr==8 && c20_run() && rd==8);
"""+s[b:]
import re
if 'c26_rd' in (p.parent/'manet-var53c24-inbox.h').read_text():
    s=re.sub(r'\b(wr|rd|fifo)\b',r'c26_\1',s)
p.write_text(s.replace('c25: 95','c26: 95'))
