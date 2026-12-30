"""Bind A750 tiled output to actual draw and present events within one boot."""
import re,sys,json
from pathlib import Path
from manet_var53c28_log import check as base,HEADER,distribution

def tiles(s):
    events=re.findall(r'manet-gpu: c29 ([^\r\n]+)',s)
    if not events or len(events)%2!=1:return
    n=(len(events)-3)//2
    if not 1<=n<=8 or events[-1]!=f'done={n} restored=382':return
    bands=re.findall(r'manet-gpu: c29a frame=(\d+) band=(\d+) corrected=(\d+)',s)
    if bands and len(bands)!=n:return
    frames=[]
    prev=0
    for i in range(n+1):
        m=re.fullmatch(fr'b={i} frame=(\d+) sid=(\d+) fence={0x2900+i:#x} pos={527+145*i} guard=0 bad=(\d+) seam=(\d+) max=(\d+) varied=(\d+) mask=(0x[0-9a-f]+|0)',events[2*i])
        t=re.fullmatch(fr'ns={i} stage=(\d+) gpu=(\d+) check=(\d+) age=(\d+)',events[2*i+1])
        if not m or not t:return
        f,sid,bad,seam,err,varied,mask=[int(x,0) for x in m.groups()]
        stage,gpu,verify,age=map(int,t.groups())
        if mask>=1<<23:return
        band=120
        if bands and i:
            frame,band,corrected=map(int,bands[i-1])
            if frame!=f or corrected!=bad or not 5<=band<=126 or bad>33120:return
            if (err<=2)!=(mask==0x7fffff) or 23-mask.bit_count()>bad:return
        elif not 23-mask.bit_count()<=bad<=(23-mask.bit_count())*1440:return
        if seam>min(46,bad) or err>255 or bool(bad)!=bool(err) or varied>33120:return
        if min(stage,gpu,verify)<=0:return
        if not i:
            if f or sid or age or not varied:return
        elif f<=prev or not sid or age<stage+gpu+verify:return
        prev=f
        frames.append(dict(frame=f,sid=sid,band=band,bad=bad,seam=seam,max_channel_error=err,
            varied=varied,valid_mask=mask,stage_ms=stage/1e6,gpu_ms=gpu/1e6,
            check_ms=verify/1e6,age_ms=age/1e6,used_rows=0))
    draws=re.findall(r'manet-c29: draw=(\d+) sid=(\d+) mask=(0x[0-9a-f]+)',s)
    if len(draws)!=s.count('manet-c29: draw='):return
    for f,sid,mask in draws:
        v=next((x for x in frames[1:] if x['frame']==int(f) and x['sid']==int(sid)),None)
        if not v or v['used_rows'] or not int(mask,0) or int(mask,0)&~v['valid_mask']:return
        marker=f'manet-c29: draw={f} sid={sid} mask={mask}'
        if f'manet-frame: shown={f} layers=1 graphics=1 base={sid} at=' not in s.split(marker,1)[1]:return
        v['used_rows']=int(mask,0).bit_count()
    return frames

def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        records=tiles(part)
        if not records:continue
        if 'manet-gpu: c29a ' in part and part.count('manet-gpu: c29a ')!=len(records)-1:continue
        part=re.sub(r'manet-gpu: c29a [^\r\n]+','',part)
        r=base(prefix+re.sub(r'manet-gpu: c29 [^\r\n]+','',part))
        if not r['verified'] or r['frame_ids'][-1]>=records[1]['frame']:continue
        r['probe29']=records[0]
        r['tiles']=records[1:]
        r['used_rows']=sum(v['used_rows'] for v in records)
        r['tile_times']={k:distribution([x[k] for x in records[1:]]) for k in ('stage_ms','gpu_ms','check_ms','age_ms')}
        r['verified']=bool(r['used_rows'])
        return r
    return {'verified':False,'desktop_composition':False}
if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text(encoding='utf8',errors='replace'))
    print(json.dumps(result,indent=2))
    sys.exit(int(not result['verified']))
