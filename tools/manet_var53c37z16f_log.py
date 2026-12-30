"""Check the z16f per-run rendering, timing, transport and three fixed controls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from manet_var53c37z16e_log import check as previous, require, DEFAULT_DIR
from manet_var53c37z16_log import primary, frames, cadence, improved, DIST

E_HASH=('1d0c7629efbfc111502f8ed6e0c291eb63260429f622b277aa3dbd02db8680da',
        'aaa53161ef85f76c30df436600e6f8f37aef7158fa859721f4d3363eaa7e69d8')
TAGS=('half','rect','supercircle','over')
OPS='group kind bucket calls checked bad wins fast pixels skipped orig opt probes hits audits stored'.split()
SVC='gaps other timed distinct same wait late total peak age pair'.split()
BOUNDS=((1,15),(16,63),(64,256),(257,2048))
PREFIX='manet-z16f: '


def reference_e():
    all_frames=[]
    for suffix,pin in zip(('','a'),E_HASH):
        data=(DIST/f'xnu-var53c37z16e-auto-startup-ram2c-container-t291{suffix}.log').read_bytes()
        require(hashlib.sha256(data).hexdigest()==pin,'wrong z16e control')
        all_frames.extend(frames(data.decode('utf8','replace')).values())
    return cadence(all_frames)


def records(text,prefix,keys,named=False):
    key=PREFIX+prefix+(keys[0]+'=' if named else '')
    p=PREFIX+prefix+' '.join((k+'=' if named else '')+r'(\d+)' for k in keys)
    found=re.findall(p+r'(?=\r?\n|$)',text)
    require(len(found)==text.count(key)>0,'malformed or missing '+key)
    return [dict(zip(keys,map(int,v))) for v in found]


def kernels(text):
    out=dict(verified=False)
    try:
        s=primary(text)
        status,=records(s,'',['enabled','bins','rejects'],True)
        items=records(s,'op ',OPS)
        out.update(status=status,items=items)
        require(status==dict(enabled=7,bins=len(items),rejects=0),'incomplete kernel set or mismatch')
        seen=set()
        for a in items:
            g,k,b=ident=tuple(a[n] for n in OPS[:3])
            require(g in (0,8,9) and k<4 and b<4 and ident not in seen,'invalid or duplicated op')
            seen.add(ident)
            lo,hi=BOUNDS[b]
            f,c,h=a['fast'],a['checked'],a['hits']
            require(a['calls']==f+c+a['skipped']>0 and not a['bad'] and a['wins']<=c and
                    lo*f<=a['pixels']<=hi*f and (not f or (c>=32 and a['wins']>=17 and
                    a['orig'] and a['opt'])),'unverified pixel operation')
            require(h<=f and a['audits']==(h+255)//256 and
                    h+a['stored']<=a['probes']<=a['calls'] and
                    (not a['probes'] or (k in (1,2) and b==2)), 'bad mask cache totals')
        groups=out['groups']={}
        for name,phases in [('drag',(8,)),('release',(9,)),('down',(8,9)),('all',(0,8,9))]:
            groups[name]={}
            for k,key in enumerate(TAGS):
                values=[a for a in items if a['group'] in phases and a['kind']==k]
                d=groups[name][key]={t:sum(a[t] for a in values) for t in OPS[3:]}
                d['paired_tick_ratio']=round(d['orig']/d['opt'],3) if d['opt'] else None
        require(all(groups['drag'][k]['fast']>0 for k in TAGS[:3]),'missing accelerated drag kernel')
        out['verified']=True
    except (ValueError,KeyError) as exc:
        out['error']=str(exc)
    return out


def service(text,report):
    out=dict(verified=False)
    try:
        s=primary(text)
        d,=records(s,'service ',SVC,True)
        states,=records(s,'states ',['idle','copying','first','sealed','pending','closed'])
        out.update(stats=d,states=states)
        t=report['transport_z16e']
        u=t['client']
        b=report['batch_z16e']
        total=b['totals']
        require(sum(states.values())==u['poll'] and u['poll']>=2 and d['late']<u['poll'] and
                d['peak']<=d['total'] and d['gaps']<=d['distinct'] and
                total['paired']<=d['distinct']<=u['valid']//2,'inconsistent service')
        out['mean_poll_us']=round(d['total']/(u['poll']-1),1)
        rows=report['waits_z16e']['rows']
        phase={r['frame']:r['phase'] for r in rows}
        pairs=out['pairs_by_source_phase']={}
        for i in b['batches']:
            if i['count']==2:
                k=str(phase.get(i['src'],'warmup'))
                pairs[k]=pairs.get(k,0)+1
        require(t['verified'] and total['paired']>0 and not u['thread'],'no independently retired pair')
        out['verified']=True
    except (ValueError,KeyError,TypeError) as exc:
        out['error']=str(exc)
    return out


def clocks(text,trace):
    out=dict(verified=False)
    try:
        s=primary(text)
        a=records(s,'link ','id start first last ticks peak end'.split())
        require(len(a)==2 and {x['id'] for x in a}=={0,1},'missing cadence link')
        for x in a:
            when=trace['phases']['8' if x['id'] else '2']['event']['posted']
            x.update(start_relative_us=x['start']-when,first_relative_us=x['first']-when if x['first'] else None)
        out['links']=a
        require(s.count(PREFIX+'listen=0')==1 and all(x['start'] and x['ticks']>1 and
            x['start']<=x['first']<=x['last']<=x['end'] for x in a),'no cadence callbacks')
        out['verified']=True
    except (ValueError,KeyError) as exc:
        out['error']=str(exc)
    return out


def performance(now,old,d,e):
    return {tag:improved(now,ref) for tag,ref in [('z15b',old),('z16d',d),('z16e',e)]}


def check(text,directory=DEFAULT_DIR):
    r=previous(text,directory)
    k=kernels(text)
    w=service(text,r)
    links=clocks(text,r['waits_z16e'])
    e=reference_e()
    gains=performance(r['display_cadence'],r['reference_z15b'],r['reference_z16d'],e)
    ok=bool(r['functional_z16e'] and k['verified'] and w['verified'])
    r.update(kernels_z16f=k,service_z16f=w,clocks_z16f=links,reference_z16e=e,gain_z16f=gains,
             functional_z16f=ok,performance_z16f=all(gains.values()),verified_z16f=ok and all(gains.values()))
    return r


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    data=args.log.read_bytes()
    r=check(data.decode('utf8','replace'))
    r['log_sha256']=hashlib.sha256(data).hexdigest()
    with args.output.open('x',encoding='utf8') as f:
        json.dump(r,f,indent=2);f.write('\n')
    for k in ('log_sha256','functional_z16','functional_z16b','functional_z16e','functional_z16f',
              'gain_z16f','verified_z16f','clocks_z16f','service_z16f','blend_z16b'):
        print(k,r[k])
    for k in ('desktop_z16','profile_z16b','sampler_z16e','batch_z16e','transport_z16e','waits_z16e',
              'first_z16e','kernels_z16f'):
        v=r[k]
        print(k,v.get('error') or v.get('errors') or v.get('totals') or v['verified'])
    for k in ('gestures','down','down_drag','down_release'):
        print(k,r['display_cadence'][k])
