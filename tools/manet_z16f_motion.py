"""Reconcile sparse layer-0 probe37 checksums with desk37 completion and atlas samples.
A match to the black-grid constant is evidence about 750 input samples only.
It is not proof of a black frame, scanout, or display of a particular UI.
"""
from collections import Counter
from hashlib import sha256
import argparse
import json
import re
from manet_var53c37z16_log import DIST,frames,primary,stats
from manet_var53c37z16e_log import require,timing

def solid(value):
    h=2166136261
    for _ in range(256,1664,48):
        for _ in range(32,820,32):
            h=(h^value)*16777619&0xffffffff
    return h

BLACK=solid(0xff000000)
PAT=r'manet-c30: probe37 phase=(\d+) frame=(\d+) hash=(\d+) at=(\d+)'
REPEAT_LOG='2b889165e2ae6e6af192f89b7a65d49d1ea4bc000368a2d86482fd6bcab210ae'
REPEAT_JSON='257104a907e35b6d80b528dca9bb544c6b6926aef6813a3a7a57fc42bb1c9e98'


def atlas_range(group,first,last):
    """Include all completion records between the sampled endpoints, inclusively."""
    rows=[r for r in group if first<=r['frame']<=last]
    require([r['frame'] for r in rows]==list(range(first,last+1)), 'incomplete atlas interval')
    counts=Counter(r['content'] for r in rows)
    consecutive=peak=0
    for r in rows:
        consecutive=consecutive+1 if r['content']=='idle' else 0
        peak=max(peak,consecutive)
    return dict(frames=len(rows),changed=counts['changed'],idle=counts['idle'],
                other=len(rows)-counts['changed']-counts['idle'],max_consecutive_idle=peak)


def stopped_repeat(directory=DIST):
    """A failed repeat is a test result, not a second performance sample."""
    stem='var53c37z16f-auto-startup-ram2c'
    log=directory/('xnu-'+stem+'-container-t291a.log')
    report=directory/(stem+'-a.json')
    data,body=log.read_bytes(),report.read_bytes()
    require(sha256(data).hexdigest()==REPEAT_LOG,'wrong repeat log')
    require(sha256(body).hexdigest()==REPEAT_JSON,'wrong repeat report')
    details=json.loads(body)
    require(details['log_sha256']==REPEAT_LOG and not details['verified_z16f'],
            'repeat result mismatch')
    main=primary(data.decode('utf8','replace'))
    timeout,=re.findall(r'manet-z15b: timeout plan=(\d+) ms=(\d+) shown=0\b',main)
    plan,stop=map(int,timeout)
    require(stop>=plan+1500 and
            re.findall(r'manet-c30: auto37 stop=0 step=0 reader=1 ms=(\d+)\b',main)==[str(stop)],
            'unexpected repeat timeout')
    require(not any(token in main for token in ('manet-z16d: hid ','manet-c30: ack37 ',
            'manet-c30: auto37 up=','manet-z4: down ')) and
            not any(x['p']>=2 for x in frames(main).values()) and
            not details['input']['batches'] and not details['waits_z16e']['rows'] and
            details['display_cadence']['gestures']['n']==0 and
            details['display_cadence']['gestures']['fps'] is None,'repeat contains gesture data')
    return dict(log=log.name,sha256=REPEAT_LOG,report=report.name,report_sha256=REPEAT_JSON,
                reason='warmup_timeout_before_first_down',plan_ms=plan,stop_ms=stop,shown=0,
                gestures=0,fps=None,eligible_for_pooling=False)


def motion(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,'wrong motion log')
    text=data.decode('utf8','replace')
    main=primary(text)
    f=frames(text)
    trace=timing.analyze(text)
    rows=trace['rows']
    index={r['frame']:r for r in rows}
    waits={}
    for ln in re.findall(timing.SHOW,main):
        w={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',ln)}
        if w['f'] not in index:continue
        require(w['f'] not in waits and w['n']==w['used'] and w['bad']==0 and
                abs(w['done']-index[w['f']]['done'])<=1,'invalid display result')
        waits[w['f']]=w['waitX']
    samples=[]
    seen=set()
    for p,i,h,t in re.findall(PAT,main):
        p,i,h,t=map(int,(p,i,h,t))
        if p==1:continue
        require(i not in seen,'repeated point')
        seen.add(i)
        if i not in index or f[i]['p']!=p:continue
        r=index[i]
        samples.append(dict(p=p,n=i,h=h,ticks=t,done=r['done'],atlas=r['content'],delta=r.get('delta')))
    result={}
    for p in (2,3,4,5,6,7,8,9):
        a=[v for v in samples if v['p']==p]
        group=[r for r in rows if r['phase']==p]
        require(a and group,'missing motion group')
        changes=[v for u,v in zip(a,a[1:]) if u['h']!=v['h']]
        black=[v for v in a if v['h']==BLACK]
        events=[r['done'] for r in group if r['content']=='changed']
        late=max(group,key=lambda x:x['dt'])
        runs=[]
        for item in a:
            if not runs or item['n']-runs[-1][-1]['n']!=3 or item['h']!=runs[-1][-1]['h']:
                runs.append([])
            runs[-1].append(item)
        longest=max(runs,key=lambda v:v[-1]['done']-v[0]['done'])
        common=Counter(t['h'] for t in a).most_common(1)[0]
        result[p]=dict(n=len(group),dt_peak_us=late['dt'],dt_peak_frame=late['frame'],
            peak_breakdown_us={k:late[k] for k in ('before','draw','after')},slow=sum(t['dt']>50000 for t in group),
            atlas_changes=len(events),max_change_gap_us=max([v-u for u,v in zip(events,events[1:])]or[None]),
            probe_count=len(a),unique_probe_hashes=len(set(v['h'] for v in a)),probe_transitions=len(changes),
            repeated=sum(u['h']==v['h'] for u,v in zip(a,a[1:])),black_grid_matches=len(black),
            changed_atlas_but_black_grid=sum(v['atlas']=='changed' for v in black),
            most_frequent=common[0],most_frequent_count=common[1],
            longest_same_grid=dict(first=longest[0]['n'],last=longest[-1]['n'],n=len(longest),
                hash=longest[0]['h'],span_us=longest[-1]['done']-longest[0]['done']),
            samples=a)
        elapsed=sum(t['dt'] for t in group)
        result[p]['longest_same_grid']['atlas']=atlas_range(group,longest[0]['n'],longest[-1]['n'])
        result[p]['max_consecutive_idle']=atlas_range(group,group[0]['frame'],group[-1]['frame'])['max_consecutive_idle']
        require(all(abs(sum(t[j] for j in ('before','draw','after'))-t['dt'])<=1 for t in group),
                'non-additive completion interval')
        result[p]['mean_ms']={k:round(sum(t[k] for t in group)/len(group)/1000,3)
                              for k in ('dt','before','draw','after')}
        measured=[waits[t['frame']] for t in group if t['frame'] in waits]
        result[p]['take_wait_us']=stats(measured)
        result[p]['take_wait_pct']=round(100*sum(measured)/elapsed,3) if len(measured)==len(group) else None
        result[p]['end_cpu_us']=stats(t['end_cpu'] for t in group if 'end_cpu' in t)
        result[p]['peak_content']=late['content']
        result[p]['peak_wait_us']=waits.get(late['frame'])
        result[p]['over_100ms']=sum(t['dt']>100000 for t in group)
    return dict(log=path.name,sha256=pin,unmatched_probes=len(seen)-len(samples),phases=result)


def analyze(source):
    return {tag:motion(DIST/r['path'],r['sha256']) for tag,r in source['logs'].items()}


def build_report(first_only=False):
    path=DIST/('z16f-comparison.json' if first_only else 'z16f-a-pooled-comparison.json')
    source=json.loads(path.read_bytes())
    require('z16f' in source['logs'] and ('z16f-a' in source['logs'])!=first_only,'wrong comparison set')
    result=dict(note=__doc__,black_grid_hash=BLACK,source=path.name,
                eligible_for_pooling=not first_only,runs=analyze(source))
    if first_only:
        result['excluded']={'z16f-a':stopped_repeat()}
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--first-only',action='store_true',help='preserve the failed repeat outside the motion sample')
    result=build_report(cli.parse_args().first_only)
    with (DIST/'z16f-motion.json').open('x',encoding='utf8') as out:
        json.dump(result,out,indent=2)
        out.write('\n')
    if 'excluded' in result:print('Excluded',result['excluded'])
    for tag,r in result['runs'].items():
        print(tag,'unmatched',r['unmatched_probes'])
        for p in (2,3,8,9):
            x=r['phases'][p]
            print(p,'probe',x['probe_count'],'unique',x['unique_probe_hashes'],'black',x['black_grid_matches'],
                'while changed',x['changed_atlas_but_black_grid'],'same us',x['longest_same_grid']['span_us'],
                'max frame us',x['dt_peak_us'],'change gap',x['max_change_gap_us'])
