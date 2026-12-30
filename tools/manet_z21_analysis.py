"""Separate CA source-over replies from display layers, swaps, and offscreen draws."""
import hashlib
import json
from math import ceil
from pathlib import Path
import re
from manet_var53c37z20d_log import primary, live_transcript
from manet_var53c37z20e_log import measure
from manet_z20_timing import timeline

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
def received(text,marker,fields,errors):
    matches=re.findall(re.escape(marker)+r' ([^\r\n]*)',text)
    if len(matches)!=1:
        errors.append(f'{marker} count {len(matches)}')
        return {}
    keys=fields.split()
    match=re.fullmatch(' '.join(k+r'=(\d+)' for k in keys),matches[0])
    if not match:
        errors.append('invalid '+marker)
        return {}
    return dict(zip(keys,map(int,match.groups()),strict=True))

def entries(text,what,fields,errors):
    result=[]
    names=fields.split()
    prefix='manet-z16f: CA21A ' if what=='stack' else 'manet-z16f: CA21 '
    for value in re.findall(re.escape(prefix+what)+r' ([^\r\n]*)',text):
        vals=value.split(' ')
        if len(vals)!=len(names) or not all(re.fullmatch('[0-9]+',w) for w in vals):
            errors.append('invalid '+what)
            continue
        result.append(dict(zip(names,map(int,vals),strict=True)))
    return result

def check_stacks(text,live,worker,errors):
    gpu=received(text,'manet-c30: CA21A k','stacks shared',errors)
    calls=entries(text,'stack','tag seq used shared gap',errors)
    accepted=[]
    last=0
    for c in calls:
        tag=c['tag']
        if not last<tag<=len(live):
            errors.append('stack tag')
            continue
        last=tag
        e=live[tag-1]
        if (c['seq']!=e['seq'] or c['used']!=e['used'] or not 1<=c['shared']<=e['mixed']
                or c['gap']>1000 or e['tag']!=tag):
            errors.append('inconsistent CA stack')
            continue
        if c['used']:
            accepted.append(c)
    count=len(accepted)
    total=sum(c['shared'] for c in accepted)
    if gpu and worker:
        extra=gpu['stacks']-count
        if (not 0<=extra<=min(worker['timeout'],len(calls)-count) or
                gpu['stacks']>worker['served'] or not extra<=gpu['shared']-total<=extra*256 or
                gpu['shared']>worker['mixed']):
            errors.append('stack retirement counts')
    return dict(kernel=gpu,events=calls,used=count,shared_pixels=total,
                verified=bool(count and gpu and worker and not errors))

def analyze(text,trace,valid_display,*,triple=False):
    # A whole draw may reference several distinct CPU render passes and
    # buffers. Time coincidence is explicitly weaker than IOSurface ownership.
    errors=[]
    user=received(text,'manet-z16f: CA21 user',
        'tried used banks mixed ready hits bad err served total sampled state',errors)
    kernel=received(text,'manet-c30: CA21 k','served mixed timeout banks done pixels',errors)
    old=re.findall(r'manet-z16b: eligible=(\d+) neon=\d+ bad=(\d+) sent=\d+ recv=\d+ exact=\d+ reject=(\d+) hits=\d+',text)
    live=entries(text,'live','tag seq fence phase mixed used err first last',errors)
    banks=entries(text,'bank','tag seq frame sid mixed',errors)
    if not valid_display:errors.append('unverified display trace')
    updates=[(r,s) for r,s in trace if r['m']==1]
    fences={r['n']:r for r,s in updates}
    if len(fences)!=len(updates):errors.append('duplicate display fence')
    matched=0
    latest=0
    for i,b in enumerate(banks,1):
        r=fences.get(b['seq'])
        if (b['tag']==i and 78<=b['mixed']<=78*256 and r and
            b['seq']>latest and b['frame']==r['f'] and b['sid']==r['s'] and
            r['c']==r['l']+1 and r['e']==0x3800+b['seq']):
            matched+=1
        else:errors.append('bank correlation '+str(i))
        latest=b['seq']
    latest=0
    successful=[]
    times=[]
    for i,e in enumerate(live,1):
        if e['tag']!=i or not 1<=e['mixed']<=256 or not 0<e['first']<=e['last']:
            errors.append('invalid live header '+str(i))
            continue
        if e['used']==0 and e['err'] and not e['fence'] and not e['seq'] and not e['phase']:
            continue
        if (e['used']!=1 or e['err'] or e['fence']!=0x5100+e['seq'] or
            not latest<e['seq']<=96 or not 2<=e['phase']<=9):
            errors.append('invalid direct reply '+str(i))
            continue
        latest=e['seq']
        e['duration_us']=e['last']-e['first']
        times.append(e['duration_us'])
        compatible=[r['f'] for r,s in updates if s['p']==e['phase'] and
                    s['begin']<=e['first'] and s['end']>=e['last']]
        e['frame_by_time']=compatible[0] if len(compatible)==1 else None
        successful.append(e)
    count=len(successful)
    in_time=[e['frame_by_time'] for e in successful if e['frame_by_time'] is not None]
    if user:
        if (user['bad'] or user['err'] or user['used']!=count or user['tried']!=len(live) or
            len(live)>96 or user['served']!=count+user['hits'] or user['served']>user['total'] or
            user['banks']!=len(banks) or len(banks)>256 or user['ready']>78*len(banks) or
            not 0<=user['sampled']-78*len(banks)<=78 or
            user['mixed']!=sum(b['mixed'] for b in banks) or (user['hits'] and not user['ready'])):
            errors.append('user counts or error')
        if len(old)!=1 or list(map(int,old[0]))!=[user['total']-user['served'],0,0]:
            errors.append('old and new totals')
    if kernel and (not count<=kernel['served']<=len(live) or
        not count<=kernel['served']<=count+kernel['timeout'] or
        not 0<=kernel['timeout']<=len(live)-count or
        not 0<=kernel['mixed']-sum(e['mixed'] for e in successful)<=(kernel['served']-count)*256 or
        kernel['banks']!=kernel['done'] or not len(banks)<=kernel['done']<=len(banks)+1 or
        not 0<=kernel['pixels']-sum(b['mixed'] for b in banks)<=78*256):
        errors.append('worker reference counts')
    stacks=check_stacks(text,live,kernel,errors) if triple else None
    return dict(errors=errors,worker=kernel,client=user,live=live,banks=banks,stacks=stacks,
        direct_rows=count,direct_mixed_pixels=sum(e['mixed'] for e in successful),
        direct_max_us=max(times,default=None),direct_total_us=sum(times),
        direct_p95_us=sorted(times)[ceil(len(times)*.95)-1] if times else None,
        same_interval_rows=len(in_time),same_interval_changed_frames=len(set(in_time)),
        correlated_banks=matched,correlated_async_rows=matched*78,
        full_surface_multilayer_swaps=sum(r['l']>1 for r,s in updates),
        max_surface_layers=max((r['l'] for r,s in updates),default=None),
        direct_confirmed=bool(count and not errors),
        cache_confirmed=bool(matched and user.get('hits') and not errors),
        panel_fps=None)

def report(path,*,receipt_review=False):
    raw=path.read_bytes()
    main=primary(live_transcript(raw.decode('utf8','replace'))[0])
    trace=[]
    stats=measure(main,trace=trace)
    stats['retired']=re.findall(r'manet-z16k: retired=(\d+) fence=(\d+) surface=(\d+) complete=(\d+)',main)
    timing=timeline(main,stats,trace)
    original=timing.get('reason','pass')
    if receipt_review and original=='final fence or surface':
        timing=timeline(main,stats,trace,receipt_review=True)
    result=analyze(main,trace,bool(timing.get('rows')),triple=path.name.startswith(('xnu-var53c37z21a-','xnu-var53c37z21b-')))
    result.update(kernel_timing_gate=original,receipt=timing.get('receipt'))
    result.update(source=path.name,sha256=hashlib.sha256(raw).hexdigest(),
                  timeline_gate=timing.get('reason','pass'),all_logged=stats['all_logged'])
    return result

if __name__=='__main__':
    import sys
    version=sys.argv[1] if len(sys.argv)==2 else 'z21'
    if not re.fullmatch('z21[ab]?',version):raise SystemExit('z21, z21a or z21b')
    path=DIST/f'xnu-var53c37{version}-auto-startup-ram2c-container-t351.log'
    data=report(path,receipt_review=True)
    dst=DIST/f'desktop-{version}-ca.json'
    dst.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k not in ('live','banks')},indent=2))
    if not data['direct_confirmed'] or not data['cache_confirmed']:raise SystemExit(1)
    if version in ('z21a','z21b') and not data['stacks']['verified']:raise SystemExit(1)
