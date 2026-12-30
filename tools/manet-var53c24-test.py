from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text().replace('memset(c22,0,sizeof(c22));','memset(c22,0,sizeof(c22));memset(&c24,0,sizeof(c24));')
k='            assert(c20_first==2 && c20_latest==3 && c20_run());'
assert s.count(k)==1
s=s.replace(k,'''            assert(c20_first==2 && c20_latest==3 && !c24.state);
            image[0][0]=42;
            manet_c21_capture(4,4,px,3360);
            assert(c24.state==2);
            c24_present(4,6);
            assert(c24.state==2);
            manet_c20_present(4,1,1,4);
            assert(c24.state==3);
            image[0][0]=99;
            manet_c21_capture(5,6,px,3360);
            assert(c24.drops==1 && c24.ref[0][0]==42);
            assert(c24_take(&c19.device,1));
            c24_release(1);
            assert(!c24.state && !c24.ref[0][0]);
            manet_c21_capture(6,6,px,3360);
            manet_c20_present(6,1,1,6);
            assert(c24.ref[0][0]==99 && c20_latest==6 && c20_run());
            assert(c24.state==5 && !c24.ref[0][0]);
            manet_c21_capture(7,4,px,3360);
            assert(c24.state==5);''')
p.write_text(s.replace('c23: 95','c24: 95'))
