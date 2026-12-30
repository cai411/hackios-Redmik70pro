"""Tie each snapshot to its registration. Zero is an inconclusive property mask."""
import re,json,sys
from pathlib import Path
from manet_var53c37g_log import check as base
def check(s):
    r=base(s)
    def rows(pat):
        return list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(pat,s)))
    r['timing']=rows(r'timing37 main_us=(\d+) gate_us=(\d+)')
    keys='n round pre post pre_us post_us client_us span_us early resets'.split()
    v=rows('client37 '+' '.join(k+r'=(\d+)' for k in keys))
    r['clients']=[dict(zip(keys,x)) for x in v]
    r['probe_complete']=bool(len(r['timing'])==1 and v and [x[0] for x in v]==list(range(1,len(v)+1))==[x['n'] for x in r['registration']]
        and all(p[1]<36 and max(p[2:4])<8 and p[-1]>=p[-2] for p in v)
        and all(a[1]<b[1] for a,b in zip(v,v[1:])))
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
