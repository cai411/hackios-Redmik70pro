"""Measure cold start and within-gesture deadlines from confirmed writes."""
from pathlib import Path
from statistics import median
import json, re, sys
from manet_z96_pacing import bands, pacing
from manet_z20e_compare import primary, live_transcript, separate_d31
from manet_z23_layers import record

def regions(lines,d):
    stats=d['samplers78']['8']['texture']
    focus=d['focus95']
    hits=bands(lines,stats,focus['selection'])
    pace=record(lines,'manet-z97p: ','blocked peak')
    # A virtual strip can have a negative top if the source is edge clamped.
    rows=[s for s in lines if s.startswith('manet-z97: ')]
    names='paired distinct rejected source first0 end0 first1 end1'.split()
    match=re.fullmatch('manet-z97: '+' '.join(k+(r'=(-?\d{1,5})' if i>=4 else r'=(\d{1,10})')
                                               for i,k in enumerate(names)),rows[0]) if len(rows)==1 else None
    if not match:raise ValueError('missing dual strip counters')
    r=dict(zip(names,map(int,match.groups()),strict=True))
    slots=focus['slots']
    if len(slots)!=stats['submitted'] or r['paired']>1:raise ValueError('invalid slot count')
    for i in range(2):
        lo,hi=r['first'+str(i)],r['end'+str(i)]
        if i<len(slots):
            if not 0<hi-lo<=4096 or hits['px'+str(i)]!=slots[i]['n']*hits['uses'+str(i)]:
                raise ValueError('invalid strip accounting')
        elif lo or hi or hits['hit'+str(i)]:raise ValueError('unused slot')
    if r['paired']:
        if len(slots)!=2 or any(slots[0][key]!=slots[1][key] for key in ('kind','n','w','h','x','dx')):
            raise ValueError('geometry changed between strips')
        common=max(0,min(r['end0'],r['end1'])-max(r['first0'],r['first1']))
        height=r['end1']-r['first1']
        if height-common!=r['distinct'] or common*10>height:
            raise ValueError('excess overlapping rows')
    elif r['distinct']:raise ValueError('unpaired extra rows')
    if pace['peak']<d['current76']['8']['peak']:raise ValueError('understated wait')
    return dict(strips=r,hits=hits,wait=pace)

def audits(lines,d,b):
    t=d['samplers78']['8']['texture']
    rows=[record(lines,f'manet-z98: slot={i} ','checked failed stale patched disabled') for i in range(2)]
    if b['wait']['blocked'] or sum(x['checked'] for x in rows)!=t['checked'] or sum(x['failed'] for x in rows)!=t['diff']:
        raise ValueError('audit totals or budget')
    for i,x in enumerate(rows):
        if x['failed']+x['patched']>x['checked']:raise ValueError('excess repairs')
        if x['checked']+x['stale']+x['disabled']+b['hits']['uses'+str(i)]!=b['hits']['hit'+str(i)]:
            raise ValueError('missing row result')
    return rows

def measure(d,p):
    windows=pacing(d,p)
    t=d['timing']
    h=t['phases'][p]['held']
    start=h['start_us']
    cutoff=start+d['pan80']['end'] if p=='8' else None
    big=[r for r in t['rows'] if r['fence'] and start<=r['end']<h['stop_us']
         and r['pixels']>=1000000 and (cutoff is None or r['begin']>=cutoff)]
    for r in big:
        # A draw may have begun while its predecessor was still in flight.
        if r['dt']!=r['idle']+r['render']+r['after']:raise ValueError('time mismatch')
    cost={k:median(r[k] for r in big) if big else None for k in ('render','after','idle','pixels')}
    cost['begin_to_end']=median(r['end']-r['begin'] for r in big) if big else None
    return dict(rate=round(h['rate'],2),n_large=len(big),median=cost,
                render_in_budget=sum(r['render']<=16667 for r in big),
                large_in_budget=sum(g<=16667 for g in windows['large']['intervals']),
                upstream=d['focus90'][p]['linked'],wait=d['current76'][p]['us'],**windows)

if __name__=='__main__':
    versions=sys.argv[1:] or ['z95','z96','z97']
    dist=Path(__file__).resolve().parents[1]/'dist'
    a=json.loads((dist/(versions[-1]+'-comparison.json')).read_text(encoding='utf8'))
    for v in versions:
        d=a[v]
        if any((d['checks78'],d['checks79'],d['continuity76']['errors'])):raise ValueError(v)
        partial=d.get('confirmed_only',{})
        if d['errors']:
            if d['errors']!=['missing verified gesture timing'] or partial.get('verified') is not False:
                raise ValueError(v)
            from manet_z86_window import check
            diagnostic=check(v,d)
            if diagnostic['verified']:raise ValueError('unexpected verification')
            print(v,'unverified',json.dumps(dict(unchecked=partial['unchecked'],
                rates=diagnostic['rates'],post_intervals=diagnostic['post_intervals'])))
            d=dict(d,focus95=partial['focus95'])
        if v in ('z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
            raw=dist/f'xnu-var53c37{v}-auto-startup-ram2c-container-t236.log'
            lines=separate_d31(primary(live_transcript(raw.read_text(encoding='utf8',errors='replace'))[0])).splitlines()
            b=regions(lines,d) if v in ('z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else bands(lines,d['samplers78']['8']['texture'],d['focus95']['selection'])
            if v in ('z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):b['audits']=audits(lines,d,b)
            if v in ('z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                c=record(lines,'manet-z99: ','extra hits shrunk')
                m=record([s for s in lines if s.startswith('manet-z59: trials=')],
                         'manet-z59: ','trials hits pixels busy stop audits bad')
                if c['hits']>min(c['extra'],m['hits']) or c['extra']>m['trials'] or m['bad']:
                    raise ValueError('matrix cache counts')
                b['fallback']=c
            print(v,'bands',json.dumps(b))
        if not d['errors']:
            for p in '468':print(v,p,json.dumps(measure(d,p)))
