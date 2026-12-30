"""Cross-check real completed desktop work, and separate unchanged swaps from updates."""
from math import ceil
from pathlib import Path
import json
import re

PHASES=('上滑','上滑松手','左滑','左滑松手','右滑','右滑松手','下滑','下滑松手')


def summarize(rows):
    # Frame IDs, in order, with timings expressed in microseconds.
    changes=[item for item in rows if item['fence']]
    delta=sorted(b['end']-a['end'] for a,b in zip(changes,changes[1:]))
    return dict(samples=len(rows),confirmed=len(changes),
                duration_us=sum(r['dt'] for r in rows),
                pairs=len(delta),peak_us=max(delta,default=None),
                p95_us=delta[ceil(len(delta)*.95)-1] if delta else None,
                near100=sum(90000<=r['dt']<=110000 for r in rows),
                before_begin_over80=sum(r['idle']>=80000 for r in rows),
                trailing_us=rows[-1]['end']-changes[-1]['end'] if changes else None)


def retirement_receipt(main,data,last):
    """Secondary evidence when BOTH kernel prints have rotated out.

    manet_z16_control only copies z16_final when v_run published state 2
    after checking safe and that all requests completed. NativeMetal reports
    status 4 only after observing this state. Never fix a partial, failed,
    duplicated, malformed or contradictory kernel record with a receipt.
    """
    if data['retired'] or 'manet-z16k: retired' in main or 'manet-c30: stopV' in main:
        return None
    if main.count('manet-z16u: status')!=1 or main.count('manet-c30: D32')!=1:
        return None
    match=re.search(r'^manet-z16u: status=4 state=2 jobs=(\d+) fence=(\d+) surface=(\d+)\r?$',main,re.M)
    if not match or not match.start()<main.find('manet-c30: D31 ')<main.find('manet-c30: D32 '):
        return None
    if not 2<=last['n']<=900 or last['e']!=0x3800+last['n'] or not last['s']:
        return None
    if tuple(map(int,match.groups()))!=(last['n'],last['e'],last['s']):
        return None
    return dict(source='native_metal_receipt',jobs=last['n'],fence=last['e'],surface=last['s'],
                kernel_stop_logged=False)

def held_breakdown(rows,a,b):
    """Clip each non-overlapping interval to [down,up). Do not charge a
    previous animation or the next frame to the drag. Device conversions to
    microseconds can leave a 1 us gap between adjacent intervals."""
    sums=dict(idle=0,render=0,after=0,rounding=0)
    cursor=a
    for r in rows:
        lo=r['end']-r['dt']
        if r['end']<=a or lo>=b:continue
        if not all(k in r for k in ('idle','render','after')):return None
        start=max(lo,a)
        if not 0<=start-cursor<=1:return None
        sums['rounding']+=start-cursor
        for key in ('idle','render','after'):
            size=r[key]
            if size<0:return None
            hi=lo+size
            sums[key]+=max(0,min(b,hi)-max(a,lo))
            lo=hi
        if lo!=r['end']:return None
        cursor=min(b,lo)
    if not 0<=b-cursor<=1:return None
    sums['rounding']+=b-cursor
    if sum(sums.values())!=b-a:return None
    return sums


def held_windows(rows,events):
    """Count actual writes between input posts. Avoid assigning a whole
    preceding interval to the new gesture and avoid counting the release.
    This is separate from the original per-phase completion interval rate.
    """
    if not rows or [int(e[0]) for e in events]!=list(range(2,10)):
        return {}
    stamps={}
    prev=0
    for event in events:
        p,posted,read,start,end=map(int,event)
        if not prev<posted<=read<=start<=end:return {}
        stamps[p]=posted,end
        prev=end
    results={}
    for p in (2,4,6,8):
        a,delivered=stamps[p]
        b=stamps[p+1][0]
        if a<rows[0]['end']-rows[0]['dt'] or b>rows[-1]['end']:
            continue
        updates=[r for r in rows if r['fence'] and a<=r['end']<b]
        times=[a]+[r['end'] for r in updates]+[b]
        gaps=[y-x for x,y in zip(times,times[1:])]
        results[p]=dict(start_us=a,stop_us=b,elapsed_us=b-a,updates=len(updates),
                        rate=len(updates)*1e6/(b-a),peak_gap_us=max(gaps),
                        carry_in=sum(r['begin']<delivered for r in updates),
                        over_2_periods=sum(60*n>2000000 for n in gaps))
        part=held_breakdown(rows,a,b)
        if part:results[p]['breakdown_us']=part
    return results


def timeline(main,data,trace,*,receipt_review=False):
    """Require the whole scripted window and an unbroken chain from the warmup job."""
    if not trace or not data.get('all_logged'):
        return dict(reason='incomplete snapshot')
    if data['failures'] or data['invalid'] or data['bad'] or data['retained']['unconfirmed']:
        return dict(reason='unchecked swaps')
    gpu=[r for r,_ in trace if r['m']==1]
    if not gpu or [r['n'] for r in gpu]!=list(range(2,len(gpu)+2)):
        return dict(reason='fence sequence')
    last=gpu[-1]
    receipt=retirement_receipt(main,data,last) if receipt_review else None
    if not receipt:
        if data['retired']!=[(str(last['n']),str(last['e']),str(last['s']),'1')]:
            return dict(reason='final fence or surface')
        stops=re.findall(r'manet-c30: stopV completed=(\d+) head=\d+ safe=(\d+)',main)
        if stops!=[(str(last['n']),'1')]:
            return dict(reason='retirement')
    if any(r['m']==2 and (not r['s'] or r['l']!=1 or
                          any(r[k] for k in 'n e px c g w b v d r bad err'.split())) for r,_ in trace):
        return dict(reason='inconsistent duplicate')
    return interval_rows(main,trace,receipt)

def interval_rows(main,trace,receipt=None):
    """Group measured intervals. This helper alone cannot prove retirement."""
    rows=[]
    for r,s in trace:
        idle=min(s['gap'],max(0,s['begin']-s['done']+s['dt']))
        rows.append(dict(frame=r['f'],phase=s['p'],sid=r['s'],fence=r['e'],pixels=r['px'],layers=r['l'],
                         gpu=r['g'],dt=s['dt'],idle=idle,render=s['gap']-idle,
                         after=max(0,s['dt']-s['gap']),end=s['done'],begin=s['begin']))
    phases={p:summarize([s for s in rows if s['phase']==p]) for p in range(2,10)}
    events=re.findall(r'manet-z16d: hid p=([2-9]) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',main)
    if len(events)==main.count('manet-z16d: hid '):
        for p,window in held_windows(rows,events).items():
            phases[p]['held']=window
    if [int(e[0]) for e in events]==list(phases):
        for row in events:
            p,posted,read,start,end=map(int,row)
            if not 0<posted<=read<=start<=end:
                continue
            match=next((s for s in rows if s['phase']==p and s['fence'] and s['begin']>=end),None)
            phases[p]['hid_us']=end-posted
            phases[p]['next_update_us']=match['end']-posted if match else None
    return dict(rows=rows,phases=phases,all=summarize(rows),receipt=receipt)


def write_view(path,versions):
    view={}
    for key,d in versions.items():
        t=d.get('timing',{})
        diagnostic=False
        if not t.get('rows') and d.get('diagnostic',{}).get('rows'):
            t=d['diagnostic']
            diagnostic=True
        if t.get('rows') and re.fullmatch('(?:z20[a-z]|z21[ab]?|z22[a-z]?|z23|z24[dp]?)',key):
            view[key]=dict(rows=t['rows'],phases=t['phases'],summary=t['all'],
                           elapsed=d['retained']['elapsed_us'],sha256=d['sha256'])
            if diagnostic:view[key]['diagnostic']=True
            if d.get('touch'):
                view[key]['input']=d['touch']['phases']
            layers=d.get('layers_z23')
            if key=='z23' and layers and not layers.get('errors'):
                view[key]['mix']=[{k:a[k] for k in ('first','reuse','direct','full')} for a in layers['groups']]
            if t.get('receipt'):view[key]['receipt']=t['receipt']
            stripe=d.get('stripe')
            if key.startswith('z22') and stripe and not stripe.get('errors'):
                view[key]['stripes']=[{name:g[name] for name in
                    ('px','fpx','rpx','cpx','apx','cpu_edge_px','sent','failed','busy','seen')}
                    for g in stripe['groups']]
            ca=d.get('ca')
            if ca is not None:
                # Only show measured and cross-checked client events. Correspondence
                # to a display frame is temporal, not proof of buffer ownership.
                view[key]['ca_ok']=not ca['errors']
                if not ca['errors']:
                    stacks={e['tag'] for e in (ca.get('stacks') or {}).get('events',[]) if e['used']}
                    view[key]['calls']=[dict(phase=e['phase'],layer_count=3 if e['tag'] in stacks else 2,
                                             frame=e['frame_by_time'],us=e['duration_us'])
                                        for e in ca['live'] if e['used']]
    if not view:
        return False
    # The report is offline. No raw device strings or file paths are embedded.
    encoded=json.dumps(dict(names=PHASES,tests=view),ensure_ascii=False,separators=(',',':'))
    template=Path(__file__).with_name('manet-z20-timing.html').read_text(encoding='utf8')
    path.write_text(template.replace('/*TRACE_DATA*/',encoded.replace('<',r'\u003c')),encoding='utf8')
    return True
