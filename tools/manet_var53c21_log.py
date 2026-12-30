"""Bind the real-layer comparison to the fourth submission in one log copy."""
import re,sys
from pathlib import Path
from manet_var53c20_log import check as worker,HEADER

def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        if 'manet-gpu: c21 ' not in part or 'manet-gpu: c20 complete=' not in part:continue
        # A timestamped partial replay can follow the completed worker.
        end=re.search(r'manet-gpu: c20 complete=[^\r\n]*',part)
        part=part[:end.end()]
        out=worker(prefix+part)
        if not out['verified']:continue
        lines=re.findall(r'manet-gpu: ([^\r\n]+)',part)
        tile=[l for l in lines if l.startswith('c21 ')]
        if len(tile)!=1:continue
        m=re.fullmatch(r'c21 shown=(\d+) sid=(\d+) stride=(\d+) y=880 bgra=26496 varied=([01]) inverse=26624 packets=16 fence=5 errors=0 pad=0 guards=0',tile[0])
        frame=re.search(r'manet-frame: shown=(\d+) layers=[0-9a-f]+ graphics=1 base=(\d+) at=',part)
        if not m or not frame or frame.groups()!=m.groups()[:2] or int(m[1])!=out['trigger']:continue
        if int(m[3])<3312 or int(m[3])%4:continue
        i=lines.index(tile[0])
        if not lines.index('c1 dma=1 value=0xa7500004')<i<lines.index('c20 returned=1 done=4 busy=0 failed=0 detached=1 shown='+str(out['at_return'])):continue
        if not lines[i-1].startswith('c1 fence=5 actual=5 r=382 w=382 ') or not lines[i+1].startswith('c1 fence=7 actual=7 '):continue
        return dict(out,sid=int(m[2]),stride=int(m[3]),nonuniform=bool(int(m[4])),pixels=26496,errors=0,pad_errors=0,guard_errors=0)
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
