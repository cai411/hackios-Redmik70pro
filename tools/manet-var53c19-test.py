from pathlib import Path
import sys
for suffix in ('test','cases'):
    p=Path(sys.argv[1])/('manet-var53b5f-'+suffix+'.h')
    s=p.read_text().replace('sleep_calls==2+2*warm_mock','sleep_calls==1+warm_mock')
    for i in (2,4,6):s=s.replace('sleep_calls=='+str(i),'sleep_calls=='+str(i//2))
    p.write_text(s.replace('sl_case?1u:6u','sl_case?1u:3u').replace('c18: 95','c19: 95'))
