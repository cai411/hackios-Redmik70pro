"""Correlate right release, VSync sends and SwapBegin on the kernel timebase."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37m_log import check as previous, distribution


def right(s):
    lifts = {int(sec)*1000000+int(frac) for sec,frac in re.findall(
        r'\[\s*(\d+)\.(\d{6})\]: manet-c30: auto37 up=2 ms=\d+ count=26',s)}
    if len(lifts)!=1:
        return None
    up = lifts.pop()
    ticks = sorted(set(tuple(map(int,x)) for x in re.findall(
        r'sync37 n=(\d+) due=(\d+) sent=(\d+) rc=(\d+)',s)), key=lambda x:x[2])
    contiguous = bool(ticks) and all(b[0]==a[0]+1 and b[1]>a[1] for a,b in zip(ticks,ticks[1:]))
    frames = {}
    for line in re.findall(r'desk37 p=7 n=\d+ [^\r\n]*? done=\d+', s):
        r = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if not {'n','dt','gap','begin','end','px'} <= r.keys():
            continue
        if frames.setdefault(r['n'],r)!=r:
            raise ValueError('frame conflict')
    early = [r for r in frames.values() if 0<=r['done']-up<1300000]
    def detail(r):
        start = r['done']-r['dt']
        begin = r['begin']
        sends = [x for x in ticks if start<x[2]<=begin]
        return dict(n=r['n'],after_up=r['done']-up,dt=r['dt'],px=r['px'],
                    previous_px=frames.get(r['n']-1,{}).get('px'),
                    before_begin=max(0,begin-start) if begin else None,
                    swap=r['end']-begin if begin else None,after_end=r['done']-r['end'],
                    covered=bool(contiguous and begin and ticks[0][2]<=start and ticks[-1][2]>=begin),
                    sends=sends)
    return dict(n=len(early),late=sum(r['dt']>50000 for r in early),
                interval=distribution([r['dt']/1000 for r in early]),
                longest=[detail(r) for r in sorted(early,key=lambda r:-r['dt'])[:4]],
                sync_n=len(ticks),contiguous=contiguous,errors=sum(bool(x[3]) for x in ticks),
                late_us=distribution([x[2]-x[1] for x in ticks]),
                cadence_ms=distribution([(b[2]-a[2])/1000 for a,b in zip(ticks,ticks[1:])]))


def check(s):
    r=previous(s)
    r['right']=right(s)
    r['focus_bridged']=[x[1:] for x in r['focus']] in ([(1,60,63),(0,60,63)],[(1,12,15),(0,12,15)])
    return r


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
