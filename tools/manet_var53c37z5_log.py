"""Compare end-to-end downward swaps and same-thread CA samples in microseconds."""
import json
from pathlib import Path
import re
from statistics import median
import sys
from manet_var53c37z4a_log import check as previous


def samples(s, pattern, key):
    out={}
    for line in re.findall(pattern,s):
        row={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if out.setdefault(row[key],row)!=row:
            raise ValueError('conflicting '+line)
    return out


def stats(seq):
    a=sorted(seq)
    return dict(n=len(a),p50=median(a),p95=a[(95*len(a)-1)//100],peak=a[-1]) if a else {}


def downward(s):
    frames=samples(s,r'desk37 p=[789] n=\d+ [^\r\n]*? done=\d+','n')
    ends=samples(s,r'endR id=\d+ [^\r\n]*? precise=\d+','id')
    data=[]
    for n,r in sorted(frames.items()):
        if r['p']==7:continue
        x=dict(frame=n,phase=r['p'],dt=r['dt'],gap=r['gap'],draw=r['total'])
        prev=frames.get(n-1)
        if prev and 0<r['begin']<=r['end']<=r['done']:
            x['until_begin']=max(0,r['begin']-prev['done'])
            x['begin_end']=r['end']-r['begin']
            x['begin_end_after_prev']=max(0,r['end']-max(prev['done'],r['begin']))
        t=ends.get(r['id'])
        if t and t['same'] and t['precise']:
            x.update(user=t['usr'],cpu=t['cpu'],off=max(0,t['gap']-t['runnable']),
                     runnable_wait=max(0,t['runnable']-t['cpu']),core=t['core'])
        data.append(x)
    keys='dt gap draw until_begin begin_end begin_end_after_prev user cpu off runnable_wait'
    return dict(rows=data,summary={k:stats(r[k] for r in data if k in r) for k in keys.split()},
                slow=sum(r['dt']>50000 for r in data))


def check(s):
    d=previous(s)
    d['downward_z5']=downward(s)
    modes=sorted({(int(t),int(enabled),int(phase)) for enabled,phase,t in
                  re.findall(r'manet-z5: expand=(\d+) phase=(\d+) at=(\d+)',s)})
    d['z5_modes']=modes
    d['verified_z5']=bool(d['verified_z4a'] and len(modes)==2 and modes[0][1:]==(1,8)
                          and modes[1][1:]==(0,0) and d['downward_z5']['rows'])
    d['z5a_release']=bool(re.search(r'manet-z5a: retain big preference phase=9\b',s))
    d['verified_z5a']=bool(d['verified_z4a'] and not modes and d['z5a_release']
                           and d['downward_z5']['rows'])
    return d


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
