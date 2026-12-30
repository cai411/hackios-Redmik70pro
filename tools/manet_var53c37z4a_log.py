"""Verify warm submissions separately, keeping all phase 2..9 frames mandatory."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37v_log import trace
from manet_var53c37z4_log import check as z4
from manet_z20_prime import valid_prime


def check(s):
    d=z4(s)
    t=trace(s,extended=True,allow_prime=True)
    d['stream_with_prime']=t
    d['legacy_rejected_jobs']=d['stream']['faults']
    o=d['onset']
    markers=set(re.findall(r'manet-z4a: prime ms=(\d+) due=(\d+) at=(\d+)',s))
    pre=t['prime_frames']
    ok=len(markers)==len(o['down'])==len(o['first'])==1 and bool(pre) and o['lead_us'] is not None
    if ok:
        ms,due,at=map(int,next(iter(markers)))
        actual,target,down=map(int,o['down'][0])
        f=o['first'][0]
        kick=t['jobs'][1]['kick']//1000
        primary=s.split('--- kernel message buffer ---',1)[0].split('--- kept lines (',1)[0]
        ok=(actual>=target==due and due>=244000 and valid_prime(primary,ms,due) and
            down-o['lead_us']<=at<=kick<down and f['frame']==pre[0] and
            f['active']==f['now']==f['submit']==1 and not o['gaps'])
        d['prime_lead_us']=down-kick
    d['verified_z4a']=bool(ok and d['verified_u'] and t['verified'] and not t['coverage']['uncovered']
        and d['scanline']['interpolated_multilevel'] and d['merged']['verified'])
    return d


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
