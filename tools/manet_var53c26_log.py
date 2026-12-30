"""Verify private copies and per-slot retirement within a single boot trace."""
import json,math,re,sys
from pathlib import Path
from manet_var53c25_log import check as pairs,HEADER

def distribution(values):
    x=sorted(values)
    if not x:return None
    return dict(n=len(x),min=x[0],median=(x[len(x)//2]+x[(len(x)-1)//2])/2,p95=x[math.ceil(len(x)*.95)-1],max=x[-1])

def check(text,*,pattern=False,latest=False,late_pair=False):
    prefix='manet-gpu: '+HEADER
    for s in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        done=re.search('manet-gpu: c20 complete=.*',s)
        if not done:continue
        s=s[:done.end()]
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',s)
        if rows.count('c26 stop reset=1 drain=1 removed=1 held=1 pool=17')!=1:continue
        cold=re.findall(r'c26 cold capture=(\d+)/(\d+) start=(\d+) ready=(\d+) kick=(\d+) retired=(\d+) checked=(\d+)',s)
        if len(cold)!=1:continue
        f,g,start,ready,kick,ret,end=map(int,cold[0])
        link=latest and 'manet-gpu: c27 trigger=1 first=0' in s
        if not (0<f<g<=kick<ret<=end and 0<start<ready<=kick):continue
        if (start<f)!=link:continue
        # Reuse the c25 validator for fences, pixel checks, power and detach.
        plain=re.sub(r'manet-gpu: c26 (?!window=)[^\r\n]+','',s)
        plain=plain.replace('c26 window=1 slots=4','c25b window=1 wait_pair=1')
        if latest:plain=re.sub(r'manet-gpu: c27 skipped=[^\r\n]+','',plain)
        r=pairs(prefix+plain,predraw=latest,link=link,late_pair=late_pair and g<=ready)
        if not r['verified']:continue
        tags=[x['shown'] for x in r['slots']]
        live={x['batch']:x for x in r['live']}
        events=[i for i,v in enumerate(rows) if v.startswith('c26 tags=')]
        if len(events)!=9:continue
        seq=0
        previous=tags[1]
        if pattern and sum(v.startswith('c26 pattern=') for v in rows)!=8:continue
        for b,i in enumerate(events):
            if not rows[i-1].startswith(f'c23 ns={b} '):break
            if pattern and b:
                if b in live:previous=live[b]['shown']
                if i+1>=len(rows) or rows[i+1]!=f'c26 pattern={b} frame={previous} target={(seq%2)^1} actual={(previous<<4)|b}':break
            if b in live:
                v=live[b]
                tags[v['slot']]=v['shown']
                if i+3+pattern>=len(rows):break
                m=re.fullmatch(fr'c26 batch={b} fifo=([0-3]) retired={seq+1}',rows[i+3+pattern])
                if not m or (not latest and int(m[1])!=seq%4):break
                v.update(fifo=int(m[1]),sequence=seq+1)
                seq+=1
            tag=f'{tags[0]}/{tags[1]}'
            if rows[i]!=f'c26 tags={b} src={tag} dst={tag}':break
        else:
            if seq!=len(live) or sum(x.startswith('c26 batch=') for x in rows)!=seq:continue
            ids=[x['shown'] for x in r['slots']+r['live']]
            times=[(int(a),int(t)) for a,t in re.findall(r'manet-frame: shown=(\d+) layers=1 graphics=1 base=\d+ at=(\d+)',s) if int(a)>=ids[1]]
            intervals=[(t-u)/24000 for (a,u),(b,t) in zip(times,times[1:]) if b==a+1 and t>u]
            for name,active in [('before_ready',False),('during_service',True)]:
                group=[v for v in live.values() if bool(v['phase'])==active]
                r[name+'_ids']=[v['shown'] for v in group]
                r[name+'_ms']={k:distribution([v['us'][k]/1000 for v in group]) for k in ('queued','retired','checked')}
            r['gaps']=[[a+1,b-1] for a,b in zip(ids,ids[1:]) if b>a+1]
            r.update(pattern_batches=8 if pattern else 0,frame_ids=ids,missing_between=ids[-1]-ids[0]+1-len(ids),
                cold_ms=dict(wake=(ready-start)/1e6,pair_gap=(g-f)/1e6,after_second=(ret-g)/1e6,
                             first_to_checked=(end-f)/1e6,ready_before_second=ready<g),
                live_ms={k:distribution([v['us'][k]/1000 for v in live.values()]) for k in ('queued','retired','checked')},
                batch_ms={k:distribution([v['us'][k]/1000 for v in r['batches'][1:]]) for k in ('stage','retired','verify')},
                display_interval_ms=distribution(intervals),pool_held=17,
                dynamic=bool(r['changed'] or any(v['changed'] for v in live.values())))
            if latest:
                counts=re.findall(r'c27 skipped=(\d+) overwritten=(\d+)',s)
                if len(counts)!=1:continue
                draws=[]
                if s.count('manet-c27:')!=s.count('manet-c27: draw='):continue
                for match in re.finditer(r'manet-c27: draw=(\d+) sid=(\d+) rows=(0x[0-9a-f]+)',s):
                    num,sid,mask=map(lambda t:int(t,0),match.groups())
                    if not 0<mask<256 or num in [v['frame'] for v in draws]:break
                    if not any(v['shown']==num and v['sid']==sid for v in live.values()):break
                    if not re.search(fr'manet-frame: shown={num} layers=1 graphics=1 base={sid} at=',s[match.end():]):break
                    draws.append(dict(frame=num,sid=sid,rows=mask.bit_count()))
                if len(draws)!=s.count('manet-c27: draw='):continue
                r.update(partial_display_input=bool(draws),link_trigger=link,ready_lead_ms=(f-ready)/1e6,draws=draws,
                    superseded=int(counts[0][0]),overwritten=int(counts[0][1]))
            return r
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text(errors='replace',encoding='utf8'),pattern='--pattern' in sys.argv[2:],latest='--latest' in sys.argv[2:])
    print(json.dumps(result,indent=2))
    sys.exit(int(not result['verified']))
