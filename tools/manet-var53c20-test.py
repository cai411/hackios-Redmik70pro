from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text()
for k,v in [
    ('warm_mock==2?0xa7500003u','warm_mock==3?0xa7500004u:warm_mock==2?0xa7500003u'),
    ('warm_mock==2?0x90030cu','warm_mock==3?0xa0030cu:warm_mock==2?0x90030cu'),
    ('f_sync==2 || f_sync==4','f_sync==2 || f_sync==4 || f_sync==6'),
    ('(v && f_sync==2 && !f_bus','(v && (f_sync==2 || f_sync==4) && !f_bus'),
    ('f_sync==1 || f_sync==3','f_sync==1 || f_sync==3 || f_sync==5'),
    ('sleep_calls==2 || sleep_calls==3','sleep_calls==2 || sleep_calls==3 || sleep_calls==4'),
    ('v==2 && sleep_calls==2','v==2 && (sleep_calls==2 || sleep_calls==3)'),
    ('warm_mock<2','warm_mock<3')]:
    assert k in s,k
    s=s.replace(k,v)
p.write_text(s)
p=d/'manet-var53b5f-cases.h'
s=p.read_text()
key='restore_case: cc[0x905c/4]=1;'
assert s.count(key)==1
p.write_text(s.replace(key,'''restore_case:
        if(!run || stop_fault==9){
            c20_first=c20_latest=c20_ready=c20_claimed=0;
            manet_c20_present(1,1,1,4);
            c20_ready=1;
            manet_c20_present(1,0,1,4);
            manet_c20_present(1,1,0,4);
            manet_c20_present(1,1,1,0);
            manet_c20_present(0,1,1,4);
            assert(!c20_run() && !c20_first && c19.done==3);
            manet_c20_present(2,1,1,4);
            manet_c20_present(3,1,1,6);
            assert(c20_first==2 && c20_latest==3 && c20_run());
            assert(!c20_run() && !c19_submit(4,0xff2655b0) && c19.done==4);
            assert(f_sync==6 && f_released==4 && sleep_calls==4 && c19_idle());
        }
        cc[0x905c/4]=1;''').replace('c19: 95','c20: 95'))
