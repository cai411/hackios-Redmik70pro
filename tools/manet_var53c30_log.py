"""Check a single c30 trace, keeping probe and actual adoption distinct."""
import json,re,sys
from pathlib import Path
from manet_var53c28_log import check as prior,HEADER,distribution

def wide(part):
    rows=re.findall(r'manet-gpu: c30 ([^\r\n]+)',part)
    n=(len(rows)-3)//2
    if not 1<=n<=8 or len(rows)!=2*n+3 or rows[-1]!=f'done={n} restored=382':return
    records=[]
    for i in range(n+1):
        m=re.fullmatch(fr'b={i} frame=(\d+) sid=(\d+) group=(\d+) fence={0x2900+i:#x} pos={457+75*i} guard=0 bad=(\d+) seam=(\d+) max=(\d+) varied=(\d+) valid=(\d+)',rows[2*i])
        t=re.fullmatch(fr'ns={i} stage=(\d+) gpu=(\d+) check=(\d+) age=(\d+)',rows[2*i+1])
        if not m or not t:return
        f,sid,g,bad,seam,err,varied,valid=map(int,m.groups())
        stage,gpu,verify,age=map(int,t.groups())
        if max(bad,varied)>141120 or g>31 or seam>min(bad,8640) or err>255:return
        if valid>98 or 98-valid>bad or (err<=2)!=(valid==98) or bool(bad)!=bool(err):return
        if min(stage,gpu,verify)<=0:return
        if not i:
            if f or sid or age or not varied:return
        elif not sid or f<=records[-1]['frame'] or age<stage+gpu+verify:return
        records.append(dict(frame=f,sid=sid,group=g,bad=bad,seam=seam,max_error=err,varied=varied,
            valid=valid,used=0,stage_ms=stage/1e6,gpu_ms=gpu/1e6,check_ms=verify/1e6,age_ms=age/1e6))
    draws=list(re.finditer(r'manet-c30: draw=(\d+) sid=(\d+) rows=(\d+)\b',part))
    if len(draws)!=part.count('manet-c30: draw='):return
    for draw in draws:
        frame,sid,count=map(int,draw.groups())
        v=next((r for r in records[1:] if r['frame']==frame and r['sid']==sid),None)
        if not v or v['used'] or not 0<count<=v['valid']:return
        if not re.search(fr'manet-frame: shown={frame} layers=1 graphics=1 base={sid} at=\d+',part[draw.end():]):return
        v['used']=count
    return records

def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        records=wide(part)
        if not records:continue
        r=prior(prefix+re.sub(r'manet-gpu: c30 [^\r\n]+','',part))
        if not r['verified'] or r['frame_ids'][-1]>=records[1]['frame']:continue
        r['probe30'],r['wide']=records[0],records[1:]
        r['used_rows']=sum(v['used'] for v in r['wide'])
        r['valid_rows']=sum(v['valid'] for v in r['wide'])
        r['times30']= {k:distribution([v[k] for v in r['wide']]) for k in ('stage_ms','gpu_ms','check_ms','age_ms')}
        r['verified']=bool(r['used_rows'])
        return r
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    r=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(json.dumps(r,indent=2))
    sys.exit(int(not r['verified']))
