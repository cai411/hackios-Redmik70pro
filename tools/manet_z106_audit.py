"""Match three-band texture reuse and worker counts to live z106 receipts."""
from pathlib import Path
import json,re
from statistics import median
from manet_z23_layers import record
from manet_z20e_compare import primary,live_transcript,separate_d31
from manet_z105_audit import analyze as previous

def audit(lines,data,slots):
    sel=record(lines,'manet-z106: ','eligible repeated deferred selected age miss')
    bands=[record(lines,f'manet-z106t: band={i} ','checked used stale') for i in range(3)]
    copies=record(lines,'manet-z106c: ','copy1 copy2 checks bad')
    batch=record(lines,'manet-z106b: ','groups spans blank covered')
    if (copies['bad'] or copies['checks']<32*sum(bool(copies[k]) for k in ('copy1','copy2'))):
        raise ValueError('direct copy audit')
    trace=data['layers_z106']['trace101']['attempts']
    if (not batch['blank']<=batch['covered']<=sum(a['covered'] for a in trace) or
        batch['blank']>sum(a['blank'] for a in trace) or
        not batch['groups']<=batch['spans']<=batch['covered']<=batch['spans']*828 or
        bool(batch['groups'])!=bool(batch['spans'])):
        raise ValueError('worker counts')
    if (not sel['selected']<=1 or not sel['selected']<=sel['repeated']<=sel['eligible'] or
        sel['miss']>data['focus95']['selection']['grid']):
        raise ValueError('admission counts')
    s=data['focus95']['slots']
    if sel['selected']:
        if not s:raise ValueError('missing strip')
        row=s[0]
        h=slots['hits']
        a=slots['audits'][0]
        pos=slots['strips']['first0']
        count=row['rows']
        if (row['kind'] not in (1,2) or row['n']!=256 or row['dx']!=65536 or row['x']%65536!=32768
            or row['x']//65536+256+(row['kind']==1)>row['w'] or pos<0
            or pos+3*count>=row['h'] or not 64<=count==min(256,(row['h']-1)//3)
            or slots['strips']['end0']!=pos+count+1 or slots['strips']['paired']):
            raise ValueError('packed strip bounds')
        if (sum(b['checked'] for b in bands)!=a['checked'] or
            sum(b['stale'] for b in bands)!=a['stale'] or
            sum(b['used'] for b in bands)!=h['uses0'] or h['px0']!=256*h['uses0']
            or any(b['used'] and not b['checked'] for b in bands)):
            raise ValueError('packed row totals')
    elif any(any(b.values()) for b in bands) or sel['miss'] or (s and sel['deferred'] and sel['age']<100000):
        raise ValueError('unselected packed strip')
    return dict(admission106=sel,bands106=bands,copies106=copies,workers106=batch)


def rawlines(root,version):
    raw=root/'dist'/f'xnu-var53c37{version}-auto-startup-ram2c-container-t236.log'
    return separate_d31(primary(live_transcript(raw.read_text(encoding='utf8',errors='replace'))[0])).splitlines()


def samples(lines):
    """Group 8 is the down gesture. Exclude native reference checks from the fast + fallback sum."""
    rows=[list(map(int,l.split()[2:])) for l in lines if l.startswith('manet-z16d: row 8 ')]
    if not rows or any(len(r)!=13 or r[6] for r in rows):
        raise ValueError('sampler trace')
    result={}
    for k in (1,2):
        selected=[r for r in rows if r[1]==k and r[3]==3]
        if len(selected)!=1:
            raise ValueError(f'expected one 256-wide row counter for kind {k}')
        r=selected[0]
        if (r[2] or min(r)<0 or r[9]!=256*r[8] or r[10]%256 or
            r[4]!=r[5]+r[8]+r[10]//256):
            raise ValueError(f'inconsistent 256-wide totals for kind {k}')
        result[f'kind{k}']=dict(fast=r[8],fallback=r[10]//256,checked=r[5])
    return result


def moves(data):
    """Posted moves are input samples. Never infer a unique frame per sample."""
    if data['errors'] or not data['touch']['timing_verified']:
        raise ValueError('unverified gesture')
    return _move_stats(data['timing'],data['moves59'],data['move_times59']['count'],data['pan80'])


def _move_stats(t,m,count,pan):
    window=t['phases']['8']['held']
    start,stop=window['start_us'],window['stop_us']
    if len(m)<2 or len(m)!=count or any(
            i!=j or not start<=p<=r<=s<=e or p>=stop or (i and p<=m[i-1][1])
            for j,(i,p,r,s,e) in enumerate(m)):
        raise ValueError('unverified move sequence')
    gaps=[b[1]-a[1] for a,b in zip(m,m[1:])]
    post=start+pan['end']
    updates=[r for r in t['rows'] if r['fence'] and post<=r['begin']<=r['end']<stop
             and r['pixels']>=1000000]
    if len(updates)<2:raise ValueError('missing post-event writes')
    periods=[v['end']-u['end'] for u,v in zip(updates,updates[1:])]
    if min(periods)<=0:raise ValueError('out of order receipt')
    return dict(count=len(m),post_median_us=median(gaps),post_peak_us=max(gaps),
                delivery_peak_us=max(r[4]-r[1] for r in m),
                before_first_large=sum(r[4]<updates[0]['end'] for r in m),
                large_median_us=median(periods),large_peak_us=max(periods),
                over33=sum(v*60>2000000 for v in periods),intervals=len(periods))


def analyze(root,data):
    lines=rawlines(root,'z106')
    if data['errors']:
        from manet_z86_window import check
        diag=data.get('confirmed_only',{})
        if (data['errors']!=['missing verified gesture timing'] or diag.get('verified') is not False or
            data['timing'].get('reason')!='unchecked swaps' or data['continuity76']['errors'] or
            check('z106',data)['verified'] is not False):
            raise ValueError('unsupported partial capture')
        m=[tuple(map(int,r.groups())) for line in lines if (r:=re.fullmatch(
            r'manet-z59: move=(\d+) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',line))]
        timing=_move_stats(diag,m,24,diag['pan80'])
        # Only copy counters needed by the sampler. The full-window rejection
        # and the unchecked receipt remain attached to the diagnostic output.
        counters=dict(data,focus94=diag['focus94'],focus95=diag['focus95'])
        status=dict(verified=False,unchecked=diag['unchecked'],errors=data['errors'])
    else:
        timing=moves(data)
        counters=data
        status=dict(verified=True,errors=[])
    result=previous(root,'z106',counters)
    result.update(audit(lines,counters,result['slots']))
    result['rows256']={v:samples(rawlines(root,v)) for v in ('z104','z105','z106')}
    result['input']=dict(timing,**status)
    result.update(status)
    return result


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    data=json.loads((root/'dist/z106-comparison.json').read_text(encoding='utf8'))['z106']
    result=analyze(root,data)
    text=json.dumps(result,indent=2)
    print(text)
    (root/'z106-audit.json').write_text(text+'\n',encoding='utf8')
