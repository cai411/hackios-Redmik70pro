from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5f-cases.h'
s=p.read_text().replace('c26_wr=c26_rd=phase26=drop26=0;', 'last27=skipped27=overwritten27=c26_wr=c26_rd=phase26=drop26=0;')
a=s.index('            assert(c26_wr==4')
b=s.index('            assert(c24.state==5 &&',a)
s=s[:a]+"""            assert(c26_wr==5 && drop26==0 && overwritten27==1);
            assert(c24_take(&c19.device,1) && c24.frame==8 && skipped27==3);
            assert(c24.ref[0][0]==8);
            c24_release(1);
            for(unsigned f=9;f<=12;f++){
                image[0][0]=f;
                manet_c21_capture(f,6,px,3360);
                manet_c20_present(f,1,1,6);
            }
            assert(c26_wr==9 && c20_run() && last27==12 && skipped27==6);
"""+s[b:]
p.write_text(s.replace('c26: 95','c27: 95'))
