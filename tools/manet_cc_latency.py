"""Offline breakdown of confirmed motion updates and pull-down event times."""
import json
import sys
from pathlib import Path
from statistics import median

NAMES = ('pan', 'presentation', 'root_load', 'module_load', 'activate',
         'gesture_dependencies', 'airdrop', 'sensor', 'status_bar', 'stretch', 'will_present',
         'module_activate', 'module_layout', 'root_layout', 'status_layout',
         'begin_transition','module_will_appear','module_did_appear','presentation_state',
         'transition_state','pan_active','presentation_change',
         'root_hidden','root_layout_if_needed','without_animation','animation_batch',
         'cc_status_bar','child_appearance','module_views','content_views','additive_batch')


def first_pan(lines, data):
    from manet_z23_layers import record
    def get(prefix, keys):
        return record([s for s in lines if s.startswith(prefix)], 'manet-z81: ', keys)
    p=get('manet-z81: first=', 'first returned event state begin done queued')
    times=get('manet-z81: union=', 'union depth sources')
    dt=p['returned']-p['first']
    if (times['depth'] or not 0<=times['union']<=dt or p['state'] not in range(4)
            or p['queued'] not in (0, 1)):
        raise ValueError('invalid pan profile')
    if p['state']==3:
        event=next((r for r in data['pacing60']['retained'] if r['event']==p['event']),None)
        if not (event and event['start']<=p['first']<=p['returned']<=event['end']<=p['begin']<=p['done']
                and dt>=16667 and (event['begin'],event['done'])==(p['begin'],p['done'])):
            raise ValueError('invalid early flush')
    elif p['begin'] or p['done']:
        raise ValueError('unexpected flush')
    calls={}
    for line in lines:
        if line.startswith('manet-z81p: '):
            r=record([line],'manet-z81p: ','op count total')
            if not 0<r['op']<len(NAMES) or not r['count'] or NAMES[r['op']] in calls:
                raise ValueError('invalid callback')
            calls[NAMES[r['op']]]=r
    if sum(r['total'] for r in calls.values())<times['union']:
        raise ValueError('missing callback')
    return dict(**p, sources=times['sources'], duration=dt, covered=times['union'], other=dt-times['union'],
                flush=p['done']-p['begin'], calls=calls)


def preparation83(lines, event):
    from manet_z23_layers import record
    p=record(lines,'manet-z83: ','seen candidates dirty displayed elapsed stopped overflow')
    if (p['overflow'] or p['stopped'] not in (0,1) or p['displayed']>48
            or not p['displayed']<=p['dirty']<=p['candidates']<=p['seen']<=512
            or event['state'] not in (0,1) or event['flush']):
        raise ValueError('preparation or event state')
    calls=event['calls']
    exclusive={}
    for line in lines:
        if line.startswith('manet-z83t: '):
            r=record([line],'manet-z83t: ','op exclusive')
            if r['op']>=len(NAMES):raise ValueError('unknown callback')
            k=NAMES[r['op']]
            if k in exclusive or k not in calls or r['exclusive']>calls[k]['total']:
                raise ValueError('invalid exclusive time')
            exclusive[k]=r['exclusive']
    if exclusive.keys()!=calls.keys() or sum(exclusive.values())!=event['covered']:
        raise ValueError('inconsistent exclusive time')
    return dict(**p,exclusive=exclusive)


def peak_ranges84(lines, data):
    """Longest invocation per method within the first marked event, in us."""
    from manet_z23_layers import record
    event = data['first81']
    calls = event['calls']
    entries = {}
    if event['state'] != 1 or not event['sources']:
        raise ValueError('first presentation event missing')
    row = next((r for r in data['pacing60']['retained'] if r['event']==event['event']),None)
    if not row or (row['start'],row['end']) != (event['first'],event['returned']):
        raise ValueError('presentation/event mismatch')
    for line in lines:
        if not line.startswith('manet-z84: '):
            continue
        r = record([line], 'manet-z84: ', 'op offset peak')
        i = r['op']
        if not 0<i<len(NAMES) or not (data['control79']['hook'] & (1<<i)):
            raise ValueError('unexpected measurement')
        k = NAMES[i]
        if k not in calls or k in entries:
            raise ValueError('missing or duplicate method')
        item = calls[k]
        end = r['offset'] + r['peak']
        if end>event['duration'] or not r['peak']<=item['total']<=r['peak']*item['count']:
            raise ValueError('out of bounds measurement '+k)
        entries[k] = dict(start=r['offset'],end=end,peak=r['peak'],count=item['count'],
                          exclusive=data['prep83']['exclusive'][k])
    if entries.keys()!=calls.keys():
        raise ValueError('incomplete method ranges')
    return dict(sorted(entries.items(),key=lambda pair:pair[1]['start']))


def children85(lines, data):
    """Nested per-class timings are separate from the presentation counters."""
    from manet_z23_layers import record
    import re
    raw=record(lines,'manet-z85: ','hooks block attempts animated wraps called bins drop depth')
    if (raw['hooks']>3 or raw['block']>1 or raw['drop'] or raw['depth'] or
            raw['animated']>1 or raw['called']!=raw['wraps'] or
            raw['wraps']>min(raw['block'],raw['attempts']) or raw['bins']>96):
        raise ValueError('invalid lifecycle counters')
    result={}
    for line in lines:
        if not line.startswith('manet-z85t: '):continue
        m=re.fullmatch(r'manet-z85t: k=([1-4]) calls=([0-9]+) repeat=([0-9]+) self=([0-9]+) peak=([0-9]+) class=(.+)',line)
        if not m:raise ValueError('invalid class timing record')
        kind,n,repeat,own,peak=map(int,m.groups()[:5])
        name=m[6]
        group=('begin','finish','layout_before_or_after','layout_during')[kind-1]
        rows=result.setdefault(group,{})
        if name in rows or not n or repeat>n or (kind<3 and repeat) or own>n*peak:
            raise ValueError('invalid class accounting')
        if peak>data['first81']['duration']:raise ValueError('invalid class peak')
        rows[name]=dict(count=n,repeated=repeat,exclusive=own,peak=peak)
    if sum(map(len,result.values()))!=raw['bins']:
        raise ValueError('missing class records')
    sums={group:sum(row['exclusive'] for row in rows.values()) for group,rows in result.items()}
    total=sum(sums.values())
    child=total-sums.get('layout_before_or_after',0)
    # A view layout can wrap the child lifecycle. Its self time excludes
    # all timed descendants. Do not add these values to the z84 totals.
    if (total>data['first81']['duration'] or
            child>data['first81']['calls'].get('child_appearance',{}).get('total',0)):
        raise ValueError('class times exceed enclosing event')
    return dict(raw,by_class=result,exclusive_us=sums,child_us=child)


def focus86(lines, data):
    """Do not add nested timings to the enclosing event or to each other."""
    from manet_z23_layers import record
    c=record(lines,'manet-z86: ','hook found buttons ready loaded skip stop prep init elapsed')
    g=record(lines,'manet-z86g: ','tx calls changed already restored depth elapsed after later')
    accounted=c['ready']+c['loaded']+c['skip']
    if (c['hook']>3 or c['found']>1 or c['stop']>1 or c['buttons']>12*c['found']
            or accounted>c['buttons'] or (accounted<c['buttons'])!=bool(c['stop'])
            or (c['init'] and not c['hook']&1) or (not c['init'] and c['elapsed'])):
        raise ValueError('inconsistent connectivity preparation')
    if (g['tx']>1 or g['depth'] or g['restored']!=g['changed']
            or g['changed']+g['already']!=g['tx']*g['calls']
            or (g['after'] and not c['hook']&2) or (not g['after'] and g['later'])):
        raise ValueError('inconsistent glass action restoration')
    if max(c['elapsed'],g['elapsed'])>data['first81']['duration']:
        raise ValueError('focus times exceed presentation event')
    return dict(connection=c,glass=g)

def focus87(lines, data):
    """Keep the full panel path distinct from partial tile and scratch writes."""
    from manet_z23_layers import record
    cc=record(lines,'manet-z87c: ','compact layouts time hook add attach')
    panel=record(lines,'manet-z87p: ','tested armed incomplete busy sent whole mixed cpu invalid peak rows scale_skip')
    parent=data['focus86']['connection']
    budget=data['plane72']
    if (not cc['layouts']<=cc['compact']<=parent['ready'] or cc['time']>parent['prep']
            or cc['hook']>1 or (cc['add'] and not cc['hook']) or (not cc['add'] and cc['attach'])
            or cc['attach']>parent['elapsed']):
        raise ValueError('inconsistent collapsed view work')
    if (panel['invalid'] or panel['busy'] or panel['whole']!=panel['sent']
            or panel['armed']!=panel['incomplete']+panel['sent']
            or panel['armed']>min(panel['tested'],18) or panel['sent']>min(budget['issued'],4)
            or panel['whole']>budget['whole'] or panel['whole']*828*1792>budget['used']
            or not panel['whole']<=panel['mixed']<=panel['whole']*828*1792
            or not panel['rows']*828<=panel['peak']<=828*1792
            or (panel['whole'] and panel['rows']!=1792)):
        raise ValueError('inconsistent post-filter panel coverage')
    return dict(buttons=cc,panel=panel)

def focus88(lines,data):
    """Only confirmed complete mixed output counts toward the panel total."""
    from manet_z23_layers import record, AREA
    panel=data['focus87']['panel']
    phases={}
    for p in ('4','6','8'):
        r=record(lines,f'manet-z88a: p={p} ','armed nearest sampled in out other alias limit')
        r.update(record(lines,f'manet-z88b: p={p} ','copy full held external blended forwarded'))
        r.update(record(lines,f'manet-z88c: p={p} ','empty changed'))
        size=r['blended']+r['forwarded']
        if (r['armed']>6 or r['full']+r['empty']+size//AREA>r['armed']
                or r['changed']>896*r['empty']
                or not r['full']*AREA+r['forwarded']<=r['copy']<=r['nearest']+r['sampled']
                or r['external']>min(r['out'],r['held']) or r['held']-r['external']>r['in']
                or not size//AREA<=r['blended']<=r['held'] or size%AREA
                or size//AREA>(2 if p=='8' else 1)):
            raise ValueError('inconsistent panel inputs for phase '+p)
        phases[p]=dict(r,whole=size//AREA)
    for key in ('armed','whole'):
        if sum(r[key] for r in phases.values())!=panel[key]:
            raise ValueError('inconsistent panel total '+key)
    return phases

def focus89(lines,data):
    """Keep allocation hints, sampled bytes and confirmed panel jobs separate."""
    from manet_z23_layers import record
    phases={}
    for p in ('4','6','8'):
        a=record(lines,f'manet-z89a: p={p} ','bound plain screen prior prior_gpu avoid priority skip')
        b=record(lines,f'manet-z89b: p={p} ','saved probe hit matched cpu gpu sample diff expired busy')
        c=record(lines,f'manet-z89c: p={p} ','from to draw consumer sid serial w h pitch x y n age kind same')
        if (max(a['screen'],a['prior'],a['avoid'])>a['plain'] or a['prior_gpu']>a['prior']
                or b['hit']!=b['cpu']+b['gpu']+b['sample'] or b['matched']>b['hit']
                or b['hit']+b['diff']+b['expired']>b['probe'] or (b['hit'] and not b['saved'])):
            raise ValueError('inconsistent copy evidence '+p)
        if b['hit']:
            if (not all(c[k] for k in ('from','to','draw','sid','serial','w','h'))
                    or c['from']==c['to'] or c['consumer']<=c['draw']
                    or c['w']>4096 or c['h']>4096 or not 4*c['w']<=c['pitch']<=65536
                    or c['pitch']%4 or not 8<=c['n']<=828 or c['x']+c['n']>c['w']
                    or c['y']>=c['h'] or c['age']>=100000 or c['same']>min(1,b['matched'])
                    or c['kind'] not in (1,2,3) or not b[('cpu','gpu','sample')[c['kind']-1]]):
                raise ValueError('invalid sampled producer '+p)
        elif any(c.values()):
            raise ValueError('producer without matching bytes '+p)
        phases[p]=dict(a,**b,example=c)
    if sum(r['skip'] for r in phases.values())!=data['focus87']['panel']['scale_skip']:
        raise ValueError('inconsistent scale skips')
    return phases

def focus90(lines,data,*,coordinates=False):
    """Distinguish skipped staging writes from matching prior-layer output."""
    from manet_z23_layers import record
    phases={}
    for p in ('4','6','8'):
        a=record(lines,f'manet-z90a: p={p} ','targets armed pairs jobs ok applied mixed follow linked chain peak')
        a.update(record(lines,f'manet-z90b: p={p} ','staged front back full checked area tail'))
        total=record(lines,f'manet-z76g: p={p} ','jobs ok area used mixed zoom intermediate cpu stale us peak')
        n=a['jobs']
        if (not a['chain']<=a['follow']<=a['ok']==n<=min(16,total['ok'],a['armed'])
                or not a['pairs']<=a['armed']<=a['targets']
                or not a['mixed']<=a['applied']<=min(total['intermediate'],a['area']-a['tail'])
                or a['mixed']>total['mixed'] or bool(n)!=bool(a['applied'])
                or a['area']>total['area'] or a['area']%816 or a['tail']>815*n
                or a['area']-a['tail']>a['staged'] or max(a['front'],a['back'])>a['staged']
                or not a['chain']<=a['linked']<=min(a['mixed'] if coordinates else a['back'],a['applied'])
                or bool(a['chain'])!=bool(a['linked']) or bool(a['peak'])!=bool(n)
                or a['peak']>min(n,a['chain']+1) or bool(a['chain'])!=(a['peak']>1)
                or not min(2,n)+n//8<=a['full']<=n or a['checked']%816
                or not 2*816*n<=a['checked']<=a['area']
                or (a['full']==n and a['checked']!=a['area'])):
            raise ValueError('inconsistent upstream blending '+p)
        a['skipped_stage_bytes']=4*(a['front']+a['back'])
        a['skipped_reference_pixels']=a['area']-a['checked']
        phases[p]=a
    return phases

def focus91(lines,data):
    from manet_z23_layers import record
    result={}
    for p in ('4','6','8'):
        a=record(lines,f'manet-z91: p={p} ','skip accepted overlap changed exact remap')
        u=data['focus90'][p]
        if (a['overlap']!=a['changed']+a['exact'] or a['overlap']>u['staged']
                or not a['remap']<=u['linked']<=a['exact'] or u['pairs']>a['accepted']
                or a['accepted']+a['skip']>u['targets']):
            raise ValueError('inconsistent coordinate evidence '+p)
        result[p]=a
    return result

def focus92(lines,data):
    from manet_z23_layers import record
    result={}
    for p in ('4','6','8'):
        a=record(lines,f'manet-z92: p={p} ','defer even partial compact')
        u=data['focus90'][p]
        if (a['defer']+u['armed']>u['targets'] or a['even']>u['pairs']
                or a['partial']>u['armed'] or a['compact']>u['jobs']):
            raise ValueError('inconsistent admission counters '+p)
        result[p]=a
    return result

def focus93(lines):
    from manet_z23_layers import record
    result={}
    for p in '468':
        a=record(lines,f'manet-z93: p={p} ','jobs lead span tail tex mask matrix over tc mc xc bc')
        if (not a['jobs'] or not a['span'] or
                sum(a[k] for k in ('tex','mask','matrix','over'))>a['span'] or
                any(a[k] and not a[c] for k,c in zip(('tex','mask','matrix','over'),('tc','mc','xc','bc')))):
            raise ValueError('inconsistent worker samples '+p)
        result[p]=a
    return result

def focus94(lines):
    from manet_z23_layers import record
    matrix=record(lines,'manet-z94m: ','trials hits pixels busy stop audits bad')
    packet=record(lines,'manet-z94: ','early clipped left right down')
    n=matrix['hits']
    if (matrix['bad'] or matrix['stop']>1 or n+matrix['audits']>matrix['trials']
            or not 96*n<=matrix['pixels']<=256*n or not packet['clipped']<=packet['early']<=16):
        raise ValueError('invalid z94 matrix or early packets')
    for p,key in zip('468',('left','right','down')):
        if packet[key]>record(lines,f'manet-z91: p={p} ','skip accepted overlap changed exact remap')['accepted']:
            raise ValueError('invalid z94 recovery '+p)
    return dict(matrix=matrix,packet=packet)

def focus95(lines):
    from manet_z23_layers import record
    a=record(lines,'manet-z95: ','observed repeat cross same collision selected kind width shape axis grid covered canonical')
    m=record(lines,'manet-z95m: ','trials hits pixels busy stop audits bad')
    t=record(lines,'manet-z78: p=8 mask=0 ',
             'seen eligible locked plan submitted done area failed peak checked diff stale uses px filtered partial geometry rows')
    if (m['bad'] or m['stop']>1 or m['hits']+m['audits']>m['trials']
            or not 96*m['hits']<=m['pixels']<=256*m['hits']):
        raise ValueError('invalid left matrix output')
    if (not a['selected']==t['submitted']==t['done']<=2 or
            not a['selected']<=a['cross']+a['same']<=a['repeat']<=a['observed']<=t['eligible']
            or a['collision']>a['observed']-a['repeat'] or a['covered']>t['geometry']
            or a['canonical']>2*t['geometry']):
        raise ValueError('inconsistent texture selection')
    slots=[record(lines,f'manet-z95t: slot={i} ','kind n w h x dx rows') for i in range(a['selected'])]
    if (sum(s['rows'] for s in slots)!=t['rows'] or
            any(s['kind']>2 or not 96<=s['n']<=828 or not 8<=s['rows']<=256 or
                not 8<=s['w']<=4096 or not 16<=s['h']<=4096 or not s['dx'] for s in slots)):
        raise ValueError('invalid texture slots')
    return dict(matrix=m,selection=a,slots=slots)

def summary(data, *, diagnostic=False):
    partial = bool(data.get('errors') or not data.get('touch', {}).get('timing_verified'))
    if partial:
        timing = data.get('confirmed_only', {})
        if not (diagnostic and timing.get('verified') is False and timing.get('rows')
                and data['timing'].get('reason')=='unchecked swaps'
                and data.get('errors')==['missing verified gesture timing']):
            raise ValueError('no verified touch timing')
    else:
        timing = data['timing']
    phases = {}
    for p in ('2', '4', '6', '8'):
        h = timing['phases'][p]['held']
        a, b = h['start_us'], h['stop_us']
        updates = [r for r in timing['rows'] if r['fence'] and a <= r['end'] < b]
        ends = [a] + [r['end'] for r in updates] + [b]
        intervals = [y-x for x, y in zip(ends, ends[1:])]
        if (len(updates) != h['updates'] or min(intervals) < 0 or
                max(intervals) != h['peak_gap_us'] or sum(intervals) != h['elapsed_us']):
            raise ValueError('input window mismatch ' + p)
        i = intervals.index(max(intervals))
        render = [r['render'] for r in updates if r['begin'] >= a]
        phases[p] = dict(rate=round(h['rate'], 2), updates=len(updates),
                         longest=[ends[i]-a, ends[i+1]-a],
                         peak=max(intervals), late=sum(t*60 > 2000000 for t in intervals),
                         median_render=median(render) if render else None)
    out = dict(verified=not partial, phases=phases, layer_errors=data['layers_'+data['source_version']]['errors'])
    cc = data.get('control79')
    if not cc:
        return out
    if data.get('checks79'):
        raise ValueError(data['checks79'])
    ops = data['ops79']
    start = ops['0']['first'] or ops.get('10', {}).get('first')
    a = timing['phases']['8']['held']['start_us']
    pan = (timing if partial else data).get('pan80')
    if pan:
        ev = pan['event']
        if not a+ev['at'] <= start < a+pan['end'] or pan['end'] != ev['at']+ev['wall']:
            raise ValueError('wrong event for first pan')
        out['pan'] = dict(marker=pan.get('marker','pan'), event=ev, first=start-a, end=pan['end'])
        if pan['next_write'] is not None:
            if not pan['end'] <= pan['next_begin'] <= pan['next_write']:
                raise ValueError('write predates event end')
            out['pan'].update(wait=pan['next_begin']-pan['end'],
                              draw_to_write=pan['next_write']-pan['next_begin'],
                              write=pan['next_write'])
    out['methods'] = {}
    for index, info in ops.items():
        i = int(index)
        n = info['count']
        installed = bool(cc['hook'] & (1 << i))
        if (bool(n) != bool(info['first']) or info['peak'] > info['total']
                or info['total'] > n*info['peak'] or (n and not installed)):
            raise ValueError('inconsistent method counters ' + index)
        # Aggregates report only the first start and the maximum duration.
        # Multiple calls do not identify the start of the longest one.
        out['methods'][NAMES[i]] = (dict(count=n, first=info['first']-a, peak=info['peak'],
            total=info['total']) if n else 'unused' if installed else 'unavailable')
    return out


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    diagnostic='--diagnostic' in sys.argv[2:]
    for key in [v for v in sys.argv[2:] if v!='--diagnostic'] or [list(data)[-1]]:
        print(key, json.dumps(summary(dict(data[key], source_version=key), diagnostic=diagnostic), ensure_ascii=False))
