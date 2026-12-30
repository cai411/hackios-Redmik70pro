"""Verify every c35 command and six-strip publication, including exact content changes."""
import json,re,sys
from pathlib import Path
from manet_var53c28_log import HEADER,distribution,check as prior

from manet_var53c34_log import plans



def splits(part,plans):
    rows=re.findall(r'manet-c30: chunks=(\d+) cursor=(\d+) split=(\d+(?:,\d+){7})\b',part)
    result={}
    for f,c,counts in rows:
        f=int(f)
        if f not in plans:continue
        n=plans[f]['workers']
        values=list(map(int,counts.split(',')))
        if f in result or not plans[f]['mode'] or int(c)!=76+n:return
        if sum(values)!=76 or any(values[n:]):return
        result[f]=values
    if result.keys()=={f for f,v in plans.items() if v['mode']}:return result

def trace(part,raw=False):
    def take(pattern):
        return [tuple(int(x,16) if x.startswith("0x") else int(x) for x in row) for row in re.findall(pattern,part)]
    tiles=take(r'manet-gpu: c32 tile=(\d+) frame=(\d+) group=(\d+) fence=(0x29[0-9a-f]{2}) pos=(\d+) guard=0 bad=(\d+) seam=(\d+) max=(\d+) varied=(\d+) valid=(\d+) stage=(\d+) gpu=(\d+) check=(\d+) saved=(\d+) at=(\d+)')
    batches=take(r'manet-gpu: c32 batch=(\d+) frame=(\d+) sid=(\d+) valid=(\d+) capture=(\d+) queue=(\d+) age=(\d+) at=(\d+)')
    hits=take(r'manet-gpu: c32 hit=(\d+) sid=(\d+) group=(\d+) original=(\d+) valid=(\d+) ns=(\d+) at=(\d+)')
    if len(batches)!=8 or len(tiles)!=49 or part.count('manet-gpu: c32 ')!=58+len(hits):return
    if part.count('manet-gpu: c32 done=8 restored=382')!=1:return
    pipe=take(r'manet-gpu: c33 id=(\d+) slot=(\d+) kick=(\d+) retired=(\d+) begin=(\d+) before=(\d+) after=(\d+)')
    if len(pipe)!=49 or part.count('manet-gpu: c33 ')!=49:return
    for i,(idx,slot,kick,retired,begin,before,after) in enumerate(pipe):
        t=tiles[i]
        if idx!=i or slot!=((i-1)%2 if i else 0):return
        if retired-kick!=t[11] or t[-1]-begin!=t[12] or begin<retired:return
        if i and kick-t[10]<pipe[i-1][3]:return
        if i>1 and (i-1)%6 and retired<tiles[i-1][-1]:return
        if i>=3 and kick<tiles[i-2][-1]:return
        if i%6:
            expected=0x2901+i
            if before not in (0,expected) or after not in (0,expected) or before>after:return
            if not retired<=pipe[i+1][2]<=begin:return
        elif before or after:return
    frames={}
    for i,(idx,f,g,fence,pos,bad,seam,err,varied,valid,stage,gpu,verify,saved,stamp) in enumerate(tiles):
        if raw:
            if saved not in (0,98):return
            if saved and (i<=6 or g!=tiles[i-6][2] or tiles[i][5:10]!=tiles[i-6][5:10]):return
        elif saved>valid:return
        if not stamp or (i and stamp<=tiles[i-1][-1]):return
        if idx!=i or fence!=0x2900+i or pos!=457+75*i or min(stage,gpu,verify)<=0:return
        if max(varied,bad)>141120 or seam>min(8640,bad) or err>255 or bool(err)!=bool(bad):return
        if valid>98 or 98-valid>bad or (err<=2)!=(valid==98):return
        if not i:
            if f or g or not varied:return
        elif g>31 or g!=tiles[1+6*((i-1)//6)][2]+(i-1)%6 or f!=batches[(i-1)//6][1]:return
    last=0
    for j,(b,f,sid,n,c,q,age,at) in enumerate(batches):
        rows=tiles[1+j*6:7+j*6]
        valid=[t[9] for t in rows]
        if b!=j+1 or f<=last or not sid or sum(valid)!=n or age<c+q+sum(t[12] for t in rows):return
        if rows[-1][-1]>at or rows[0][-1]<at-age+c+q:return
        tasks=pipe[1+j*6:7+j*6]
        if tasks[0][2]-rows[0][10]<at-age+c+q:return
        frames[f]=dict(observed=sum(not p[5] and bool(p[6]) for p in tasks),
                       ready_after=sum(bool(p[6]) for p in tasks),
                       first_ms=(rows[0][-1]-at+age)/1e6,group=rows[0][2],stamps=[t[-1] for t in rows],saved=sum(t[-2] for t in rows),sid=sid,valid=valid,at=at,age_ms=age/1e6,original=f,prep_ms=(c+q+rows[0][10])/1e6,
                       fence_observed_ms=sum(t[11] for t in rows)/1e6,check_ms=sum(t[12] for t in rows)/1e6)
        last=f
    counts={}
    for f,sid,group,origin,n,age,at in hits:
        if not sid or f in frames or origin>=f or origin not in frames or not age:return
        parent=frames[origin]
        if group!=parent['group'] or parent['original']!=origin or sum(parent['valid'])!=n or not n or at<=parent['at']:return
        counts[origin]=counts.get(origin,0)+1
        if counts[origin]>3:return
        frames[f]=dict(group=group,stamps=[at]*6,sid=sid,valid=parent['valid'],at=at,age_ms=age/1e6,original=origin)
    for f,sid,packed,*reach in take(r'manet-c30: draw=(\d+) sid=(\d+) packed=(\d+) reach=(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)'):
        if f not in frames:
            if packed:return
            continue
        v=frames[f]
        used=[(packed>>(8*i))&255 for i in range(6)]
        if sid!=v['sid'] or 'used' in v or packed>>48 or any(a>b for a,b in zip(used,v['valid'])):return
        if not re.search(fr'manet-frame: shown={f} layers=1 graphics=1 base={sid} at=\d+',part):return
        v.update(used=used,lead_ms=[(x-stamp)/1e6 if x else None for x,stamp in zip(reach,v['stamps'])])
    if any('used' not in v for v in frames.values()):return
    return frames,tiles

def check(text,raw=True):
    prefix='manet-gpu: '+HEADER
    # The loader may retain the window lines only in the timestamped replay.
    # Require one identical trigger and the same eight frame IDs before joining.
    text=text.replace(r'\n','\n')
    window=r'manet-gpu: c35 armed=\d+ motion=[01]\r?\nmanet-gpu: c26 window=1 slots=4'
    text=re.sub(r'(?m)^\[\s*\d+\.\d+\]: (?=manet-gpu: c(?:35 armed=|26 window=))','',text)
    windows=set(re.findall(window,text))
    if len(windows)!=1:return dict(verified=False,desktop_composition=False)
    marker=next(iter(windows))
    def ids(section):
        return re.findall(r'manet-gpu: c32 batch=(\d+) frame=(\d+) sid=(\d+) valid=\d+ capture=\d+ queue=\d+ age=\d+ at=(\d+)',section)
    replay=ids(text.rsplit(marker,1)[1])
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        if not re.search(window,part) and ids(part)==replay and len(replay)==8:
            part=part.replace('manet-gpu: c27 trigger=',marker+'\nmanet-gpu: c27 trigger=',1)
        parsed=trace(part,raw)
        if not parsed:continue
        frames,tiles=parsed
        r=prior(prefix+re.sub(r'manet-gpu: c3[235] [^\r\n]+','',part),late_pair=True)
        if not r['verified'] or r['frame_ids'][-1]>=min(frames):continue
        layout=plans(part,frames)
        if not layout:continue
        chunks=splits(part,layout)
        if chunks is None:continue
        fresh=[f for f,v in frames.items() if f==v['original']]
        changes=[(int(f),int(m)) for f,m in re.findall(r'manet-gpu: c35 frame=(\d+) changed=(\d+)',part)]
        trigger=re.findall(r'manet-gpu: c35 armed=(\d+) motion=([01])',part)
        if len(trigger)!=1 or [f for f,m in changes]!=fresh or changes[0][1]:continue
        if len({v['group'] for v in frames.values()})!=1:continue
        if any(m>=64 or any(m&(1<<j) and tiles[1+6*i+j][-2] for j in range(6)) for i,(_,m) in enumerate(changes)):continue
        joins=[(int(f),int(us)) for f,us in re.findall(r'manet-c30: join=(\d+) us=(\d+)',part) if int(f) in layout]
        if [f for f,us in joins]!=[f for f in fresh if f in chunks and layout[f]['workers']>1]:continue
        if any(us>layout[f]['base_us']+1 for f,us in joins):continue
        r.update(frames32=frames,tiles32=tiles,plans=layout,chunks=chunks,changed_masks=dict(changes),
            motion=bool(int(trigger[0][1])),armed=int(trigger[0][0]),changed_frames=sum(bool(m) for _,m in changes),
            join_ms=distribution([us/1000 for _,us in joins]),reordered=len(chunks),
            fresh_rows=[sum(frames[f]['used'][j] for f in fresh) for j in range(6)],
            fresh_draw_ms={k:distribution([layout[f][k+'_us']/1000 for f in fresh]) for k in ('base','copy','total','setup')})
        r['dynamic']=bool(r['motion'] and r['changed_frames'])
        r['prealloc']=re.findall(r'manet-c30: prealloc=(\d+) bytes=(\d+) us=(\d+)',text)[:1]
        for name,items in [('fresh',[v for f,v in frames.items() if f==v['original']]),
                           ('hits',[v for f,v in frames.items() if f!=v['original']]),('all',list(frames.values()))]:
            r[name+'_summary']=dict(frames=len(items),used=sum(sum(v['used']) for v in items),
                valid=sum(sum(v['valid']) for v in items),displayed=sum(any(v['used']) for v in items),
                **{k:distribution([v[k] for v in items if k in v]) for k in ('age_ms','first_ms','prep_ms','fence_observed_ms','check_ms')})
        r['verified']=all(sum(v['used'][j] for v in frames.values())>0 for j in range(6))
        return r
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'),raw=True)
    print(json.dumps(result,indent=2))
    sys.exit(int(not result['verified']))
