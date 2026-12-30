"""Verify every c32a command, per-band adoption and the four-fence publication time."""
import json,re,sys
from pathlib import Path
from manet_var53c28_log import HEADER,distribution,check as prior

def trace(part):
    def take(pattern):
        return [tuple(int(x,16) if x.startswith("0x") else int(x) for x in row) for row in re.findall(pattern,part)]
    tiles=take(r'manet-gpu: c32 tile=(\d+) frame=(\d+) group=(\d+) fence=(0x29[0-9a-f]{2}) pos=(\d+) guard=0 bad=(\d+) seam=(\d+) max=(\d+) varied=(\d+) valid=(\d+) stage=(\d+) gpu=(\d+) check=(\d+) saved=(\d+) at=(\d+)')
    batches=take(r'manet-gpu: c32 batch=(\d+) frame=(\d+) sid=(\d+) valid=(\d+) capture=(\d+) queue=(\d+) age=(\d+) at=(\d+)')
    hits=take(r'manet-gpu: c32 hit=(\d+) sid=(\d+) group=(\d+) original=(\d+) valid=(\d+) ns=(\d+) at=(\d+)')
    if len(batches)!=8 or len(tiles)!=33 or part.count('manet-gpu: c32 ')!=42+len(hits):return
    if part.count('manet-gpu: c32 done=8 restored=382')!=1:return
    frames={}
    for i,(idx,f,g,fence,pos,bad,seam,err,varied,valid,stage,gpu,verify,saved,stamp) in enumerate(tiles):
        if saved>valid or not stamp or (i and stamp<=tiles[i-1][-1]):return
        if idx!=i or fence!=0x2900+i or pos!=457+75*i or min(stage,gpu,verify)<=0:return
        if max(varied,bad)>141120 or seam>min(8640,bad) or err>255 or bool(err)!=bool(bad):return
        if valid>98 or 98-valid>bad or (err<=2)!=(valid==98):return
        if not i:
            if f or g or not varied:return
        elif g>31 or g!=tiles[1+4*((i-1)//4)][2]+(i-1)%4 or f!=batches[(i-1)//4][1]:return
    last=0
    for j,(b,f,sid,n,c,q,age,at) in enumerate(batches):
        rows=tiles[1+j*4:5+j*4]
        valid=[t[9] for t in rows]
        if b!=j+1 or f<=last or not sid or sum(valid)!=n or age<c+q+sum(sum(t[10:13]) for t in rows):return
        if rows[-1][-1]>at or rows[0][-1]<at-age+c+q:return
        frames[f]=dict(group=rows[0][2],stamps=[t[-1] for t in rows],saved=sum(t[-2] for t in rows),sid=sid,valid=valid,at=at,age_ms=age/1e6,original=f,prep_ms=(c+q+rows[0][10])/1e6,
                       gpu_ms=sum(t[11] for t in rows)/1e6,check_ms=sum(t[12] for t in rows)/1e6)
        last=f
    counts={}
    for f,sid,group,origin,n,age,at in hits:
        if not sid or f in frames or origin>=f or origin not in frames or not age:return
        parent=frames[origin]
        if group!=parent['group'] or parent['original']!=origin or sum(parent['valid'])!=n or not n or at<=parent['at']:return
        counts[origin]=counts.get(origin,0)+1
        if counts[origin]>3:return
        frames[f]=dict(group=group,stamps=[at]*4,sid=sid,valid=parent['valid'],at=at,age_ms=age/1e6,original=origin)
    for f,sid,packed,*reach in take(r'manet-c30: draw=(\d+) sid=(\d+) packed=(\d+) reach=(\d+),(\d+),(\d+),(\d+)'):
        if f not in frames:
            if packed:return
            continue
        v=frames[f]
        used=[(packed>>(8*i))&255 for i in range(4)]
        if sid!=v['sid'] or 'used' in v or packed>>32 or any(a>b for a,b in zip(used,v['valid'])):return
        if not re.search(fr'manet-frame: shown={f} layers=1 graphics=1 base={sid} at=\d+',part):return
        v.update(used=used,lead_ms=[(x-stamp)/1e6 if x else None for x,stamp in zip(reach,v['stamps'])])
    if any('used' not in v for v in frames.values()):return
    return frames,tiles

def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        parsed=trace(part)
        if not parsed:continue
        frames,tiles=parsed
        r=prior(prefix+re.sub(r'manet-gpu: c32 [^\r\n]+','',part))
        if not r['verified'] or r['frame_ids'][-1]>=min(frames):continue
        r.update(frames32=frames,tiles32=tiles)
        for name,items in [('fresh',[v for f,v in frames.items() if f==v['original']]),
                           ('hits',[v for f,v in frames.items() if f!=v['original']]),('all',list(frames.values()))]:
            r[name+'_summary']=dict(frames=len(items),used=sum(sum(v['used']) for v in items),
                valid=sum(sum(v['valid']) for v in items),displayed=sum(any(v['used']) for v in items),
                **{k:distribution([v[k] for v in items if k in v]) for k in ('age_ms','prep_ms','gpu_ms','check_ms')})
        r['verified']=all(sum(v['used'][j] for v in frames.values())>0 for j in range(4))
        return r
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(json.dumps(result,indent=2))
    sys.exit(int(not result['verified']))
