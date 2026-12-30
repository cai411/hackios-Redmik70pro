"""Validate four gestures and the continuous double-buffered GPU stream."""
from pathlib import Path
import json
import re
import sys
from manet_var53c37v_log import trace, previous


def check(s):
    # Preserve the legacy three-gesture statistics. All eight active
    # phases are checked against the original log below.
    for line in re.findall(r'desk37 p=[89] n=\d+ [^\r\n]+? dt=\d+',s):
        x = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if not (x['k']<=1 and x['px']<=4608000*x['k'] and x['px']%80==0
                and x['cmp']<=x['base']+1 and x['base']<=x['total']+1):
            raise ValueError('invalid downward draw counters')
    r = previous(re.sub(r'desk37 p=([89]) ',r'downW p=\1 ',s))
    acks = r['acks']
    r['queue_verified'] = (len(r['armed']) == 1 and r['armed'][0][1] == 1
        and [(i,n) for i,ms,n in r['sent']] == [(i,26) for i in range(4)]
        and r['input']['goodix'] == [(0,0,0,0)] and 'auto37 stop=' not in s
        and 'ack_error=' not in s and len(acks)==4)
    r['hid_verified'] = (r['queue_verified'] and not r['input']['virtual_failures']
        and all(a['pid']==acks[0]['pid']>0 and a['raw']==a['pass']==26*i
                and a['down']==a['up']==i and a['move']==24*i
                and not any(a[k] for k in ('merge','drop','wake','fail','late','live'))
                for i,a in enumerate(acks,1)))
    r['verified_u'] = r['blend']['verified'] and r['gpu']['verified'] and r['hid_verified']
    r['stream'] = trace(s,extended=True)
    r['verified_w'] = r['verified_u'] and r['stream']['verified']
    return r


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
