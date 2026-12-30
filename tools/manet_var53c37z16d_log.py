"""Audit z16d sampling decisions and the source and carrier of every GPU batch."""
from pathlib import Path
import argparse
import hashlib
import json
import re

from manet_var53c37z16_log import primary, improved
from manet_var53c37z16b_log import check as previous, DEFAULT_DIR
from manet_var53c37z16c_log import NAMES

ROW = 'group kind mode bucket calls verify bad wins fast pixels skipped_pixels orig opt'.split()
MISS = 'group reason calls pixels samples sample_pixels ticks'.split()
REASONS = ('unknown','length','layout','mode','weight','step','border','parameter','speed','disabled')
LENGTHS = ((1,15),(16,63),(64,255),(256,256),(0,None))
BATCH = 'batch count linear src sourceSid seq f sid fence'.split()
TOTAL = 'queued drained captured paired linear dropped pending cpu reused'.split()
PREFIX = 'manet-z16d: '


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def records(s, names, prefix=None):
    key = PREFIX + (prefix+' ' if prefix else names[0]+'=')
    pattern = PREFIX + (prefix+' ' if prefix else '') + ' '.join(
        ('' if prefix else k+'=') + r'(\d+)' for k in names) + r'(?=\r?\n|$)'
    rows = [dict(zip(names, map(int, values))) for values in re.findall(pattern,s)]
    require(len(rows)==s.count(key), 'malformed record '+key)
    return rows


def rows(text):
    s=primary(text)
    result=dict(verified=False,groups={})
    try:
        summary,=records(s,['renderer','rows','misses'])
        parts=records(s,ROW,'row')
        skips=records(s,MISS,'miss')
        result.update(rows=parts,misses=skips,renderer=summary['renderer'])
        require(summary==dict(renderer=127,rows=len(parts),misses=len(skips)), 'renderer or record count')
        seen=set()
        for a in parts:
            g,k,m,b=(a[field] for field in ROW[:4])
            require(g in (0,8,9) and k<6 and m<(1 if k else 7) and b<len(LENGTHS)
                    and (g,k,m,b) not in seen, 'invalid or repeated bin')
            seen.add((g,k,m,b))
            lo,hi=LENGTHS[b]
            a['name']=NAMES[k]
            v,f=a['verify'],a['fast']
            a['skip']=n=a['calls']-v-f
            require(a['calls']>0 and n>=0 and a['wins']<=v and not a['bad'], 'mismatched row')
            if hi is None:
                require(not (v or f or a['pixels']), 'invalid length accelerated')
            else:
                require(lo*f<=a['pixels']<=hi*f and lo*n<=a['skipped_pixels']<=hi*n,
                        'pixel count outside length bin')
            require(not f or (v>=32 and a['orig'] and a['opt'] and a['wins']>=17),
                    'acceleration without verification')
            require(v or not (a['orig'] or a['opt']), 'unexpected timing')
        missed=set()
        for a in skips:
            g,i=a['group'],a['reason']
            require(g in (0,8,9) and 0<i<9 and (g,i) not in missed and a['calls']>0 and
                    a['samples']==(a['calls']+63)//64 and a['sample_pixels']<=a['pixels'],
                    'invalid fallback')
            missed.add((g,i))
            a['name']=REASONS[i]
            a['estimated_ticks']=a['ticks']*a['calls']/a['samples']
        for g in (0,8,9):
            p=[a for a in parts if a['group']==g and not a['kind']]
            q=[a for a in skips if a['group']==g]
            require(sum(a['skip'] for a in p)==sum(a['calls'] for a in q) and
                    sum(a['skipped_pixels'] for a in p)==sum(a['pixels'] for a in q),
                    'projected fallback totals')
        for name,phases in [('gestures_2_7',(0,)),('down_drag',(8,)),('down_release',(9,)),
                            ('down',(8,9)),('gestures',(0,8,9))]:
            group=result['groups'][name]={}
            for label,keys in [('sampler',range(5)),('matrix',(5,)),('projected',(0,))]:
                items=[r for r in parts if r['group'] in phases and r['kind'] in keys]
                a={f:sum(r[f] for r in items) for f in ROW[4:]+['skip']}
                a['paired_tick_ratio']=a['orig']/a['opt'] if a['opt'] else None
                a['fast_fraction']=a['fast']/a['calls'] if a['calls'] else None
                group[label]=a
            if name in ('down_drag','down_release'):
                require(group['sampler']['pixels'] and group['projected']['calls'], 'no samples '+name)
        require({r['kind'] for r in parts}==set(range(6)), 'missing render path')
        result['verified']=True
    except ValueError as exc:
        result['error']=str(exc)
    return result


def batches(text,report):
    s=primary(text)
    result=dict(verified=False,full_layer_tree=False)
    try:
        data=records(s,BATCH)
        totals,=records(s,TOTAL)
        result.update(batches=data,totals=totals)
        blend=report['blend_z16b']
        u,g=blend['user'],blend['gpu']
        require(blend['verified'], 'blend mismatch')
        stream=report['stream_with_prime']
        jobs=stream['jobs']
        source={a['f']:a['sid'] for a in jobs.values()}
        last=0
        for i,a in enumerate(data,1):
            if not a['count']:
                require(a['batch']==i and not any(a[k] for k in BATCH[1:]),
                        'missing source with a nonempty receipt')
                continue
            seq=a['seq']
            require(a['batch']==i and a['count'] in (1,2) and a['linear']<a['count']
                    and seq>last and a['src']<=a['f'] and a['sourceSid']>0
                    and source.get(a['src'])==a['sourceSid'], 'wrong source or order')
            job=jobs[seq]
            require(all(a[k]==job[k] for k in ('f','sid','fence')) and a['fence']==0x3800+seq and
                    job['bad']==job['guard']==0 and stream['shown'][seq]['used']==seq, 'carrier mismatch')
            last=seq
        count=sum(a['count'] for a in data)
        require(0<len(data)==totals['queued']==totals['drained']<=128 and not totals['pending'] and
                len(data)<=totals['captured']<=2*len(data) and
                sum(a['count']==0 for a in data)<=totals['dropped'] and
                count==totals['captured']-totals['dropped']==u['sent']==u['recv']==u['exact']==g['rows'] and
                sum(a['count']==2 for a in data)==totals['paired'] and
                sum(a['linear'] for a in data)==totals['linear'] and
                u['hits']*256==totals['reused'] and totals['cpu']+totals['reused']==u['eligible']*256,
                'GPU, CPU and drain totals disagree')
        result.update(verified=True,paired=bool(totals['paired']),gpu_checked_pixels=count*256,
                      gpu_reused_pixels=totals['reused'],cpu_pixels=totals['cpu'])
    except (KeyError,ValueError) as exc:
        result['error']=str(exc)
    return result


def drag_gain(a):
    d=a['down_drag']
    return bool(d['fps'] and d['fps']>12.585 and d['slow_fraction']<1)


def check(text,directory=DEFAULT_DIR):
    from manet_z16d_waits import analyze
    report=previous(text,directory)
    samples=rows(text)
    gpu=batches(text,report)
    waits=analyze(text)
    gain=improved(report['display_cadence'],report['reference_z15b'])
    drag=drag_gain(report['display_cadence'])
    ok=bool(report['functional_z16b'] and samples['verified'] and gpu['verified'] and gpu.get('paired'))
    report.update(sampler_z16d=samples,batch_z16d=gpu,waits_z16d=waits,improved_z15b=gain,drag_gain_z16c=drag,
                  functional_z16d=ok,verified_z16d=bool(report['verified_z16b'] and ok and gain and drag
                                                       and waits['verified']))
    return report


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',nargs='?',type=Path)
    cli.add_argument('--cache',type=Path,default=DEFAULT_DIR)
    args=cli.parse_args()
    raw=args.log.read_bytes()
    r=check(raw.decode('utf8','replace'),args.cache)
    r['log_sha256']=hashlib.sha256(raw).hexdigest()
    if args.output:
        with args.output.open('x',encoding='utf8') as f:
            json.dump(r,f,indent=2)
            f.write('\n')
        for key in ('functional_z16','functional_z16b','functional_z16d','improved_z15b','drag_gain_z16c','verified_z16d'):
            print(key,r[key])
        for k in ('gestures','down','down_drag','down_release'):
            v=r['display_cadence'][k]
            print(k,v['fps'],v['dt_us'],v['slow'],v['slow_fraction'])
        for key in ('desktop_z16','blend_z16b','profile_z16b','batch_z16d','sampler_z16d','waits_z16d'):
            a=r[key]
            print(key,a.get('error') or a.get('totals') or a['verified'])
        print('down',r['sampler_z16d']['groups'].get('down'))
    else:
        print(json.dumps(r,indent=2))
if __name__=='__main__':main()
