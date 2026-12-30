"""Compare UIKit callback and explicit flush windows to the existing swap clock."""
import re

def pacing(text, phase, clock, *, ring=False):
    def records(tag):
        lines=re.findall(r'^manet-z60: ('+tag+r'=\d+(?: [a-z_]+=\d+)*)\r?$',text,re.M)
        return [{k:int(v) for k,v in re.findall(r'([a-z_]+)=(\d+)',s)} for s in lines]
    report={}
    for tag in ('wake','hook','row_profile'):
        rows=records(tag)
        if len(rows)!=1:return {'error':'incomplete '+tag}
        report[tag]=rows[0]
    w,h=report['wake'],report['hook']
    if w['early']>w['asked'] or (w['asked'] and not w['wake']):return {'error':'wake counts'}
    rows=records('event')
    n=h['touches']
    capacity=64 if ring else 32
    if not 0<=h['slow']<=h['flushes']<=n or (not ring and n>128):return {'error':'event counts'}
    if [r['event'] for r in rows]!=list(range(max(0,n-capacity),n)):
        return {'error':'incomplete UIKit sample'}
    previous=0
    for r in rows:
        if not 0<r['start']<=r['end']:return {'error':'event timestamps'}
        if r['begin'] or r['done']:
            if not r['end']<=r['begin']<=r['done'] or (previous and r['begin']-previous<16667):
                return {'error':'flush timestamps'}
            previous=r['begin']
    report['retained']=rows
    if not phase or not phase.get('held'):return report
    held=phase['held']
    a,b=held['start_us'],held['stop_us']
    current=[r for r in rows if a<=r['start']<b]
    # The posted HID event and a UIEvent do not share an identifier.
    # Only report window intersections. Do not pair them by ordinal.
    def overlap(first,last,lo,hi):
        total=0
        for start,end in sorted((r[lo],r[hi]) for r in rows):
            total+=max(0,min(end,last)-max(first,start))
            first=max(first,end)
        return total
    def costs(start,end):
        return dict(event_us=overlap(start,end,'start','end'),
                    flush_us=overlap(start,end,'begin','done'))
    if not ring and n==128 and rows[-1]['end']<b:
        report['held']=dict(complete=False,reason='fixed event buffer filled')
        return report
    report['held']=dict(events=len(current),flushes=sum(a<=r['begin']<b for r in rows),
        first_start_us=current[0]['start']-a if current else None,
        complete=n<=capacity or bool(rows and rows[0]['start']<a),**costs(a,b))
    report['before_begin']=[]
    for gap in (clock or {}).get('gaps',[]):
        start=a+gap['offset']
        report['before_begin'].append(dict(frame=gap['frame'],gap_us=gap['gap'],
            **costs(start,start+gap['gap'])))
    return report
