"""Verify two presented snapshots and both CP markers in one fourth service call."""
import re,sys
from pathlib import Path
from manet_var53c20_log import check as worker,HEADER

def check(text,*,retirement=False,hz=19200000):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        end=re.search(r'manet-gpu: c20 complete=[^\r\n]*',part)
        if not end:continue
        part=part[:end.end()]
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',part)
        ii=[i for i,l in enumerate(rows) if l.startswith('c22 ')]
        if len(ii)!=4 or ii!=list(range(ii[0],ii[0]+4)):continue
        i=ii[0]
        before=i-1
        if retirement:
            if [r for r in rows if r.startswith('c22c ')]!=['c22c done=1 first=0x2201 last=5 timed=1'] or not rows[before].startswith('c22c '):continue
            before-=1
        if before<0 or i+4>=len(rows) or not rows[before].startswith('c1 fence=5 actual=5 r=382 w=382 ') or not rows[i+4].startswith('c1 fence=7 actual=7 '):continue
        if 'c1 dma=1 value=0xa7500004' not in rows[:i]:continue
        early=part.split('manet-gpu: c20 worker=',1)[0]
        frames=re.findall(r'manet-frame: shown=(\d+) layers=([0-9a-f]+) graphics=1 base=([1-9]\d*) at=(\d+)',early)
        if len(frames)<2 or int(frames[1][0])!=int(frames[0][0])+1 or int(frames[1][3])<=int(frames[0][3]):continue
        slots=[]
        for j,(frame,layers,sid,_) in enumerate(frames[:2]):
            m=re.fullmatch(fr'c22 slot={j} shown={frame} sid={sid} stride=(\d+) y=880 pixels=13248 capture=(\d+) errors=0',rows[i+j])
            if not m or not int(layers,16)&1 or int(m[1])<3312 or int(m[1])%4 or not int(m[2]):break
            slots.append(dict(shown=int(frame),sid=int(sid),stride=int(m[1]),capture_us=round(int(m[2])*1000000/hz,3)))
        if len(slots)!=2:continue
        marks=re.fullmatch(r'c22 packets=8\+8 marks=0x2201/5 pending=([01]) changed=(\d+) pad=0 guards=0',rows[i+2])
        fields=('stage','post','retired','verify') if retirement else ('stage','post','first','both','verify')
        ticks=re.fullmatch(f'c22 hz={hz} '+ ' '.join(k+r'=(\d+)' for k in fields),rows[i+3])
        if not marks or int(marks[2])>13248 or not ticks:continue
        times=list(map(int,ticks.groups()))
        if min(times)<=0 or times[1:-1]!=sorted(times[1:-1]):continue
        out=worker(prefix+part)
        if not out['verified'] or out['trigger']!=slots[0]['shown'] or out['at_return']<slots[1]['shown']:continue
        if max(times)>45*hz or any(s['capture_us']>45000000 for s in slots):
            return dict(verified=False,pixels_verified=26496,errors=0,timing_invalid=True,desktop_composition=False)
        names=fields if retirement else ('stage','post','first_observed','both_observed','verify')
        return dict(out,slots=slots,pixels=26496,errors=0,changed=int(marks[2]),pending_before_second=bool(int(marks[1])),
            us=dict(zip(names,[round(t*1000000/hz,3) for t in times])))
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
