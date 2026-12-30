"""Validate the desktop stream against primary swap records and measured cadence."""
from pathlib import Path
import hashlib
import json
import re
import sys

from manet_var53c37z15b_log import check as z15b, MSG
from manet_var53c37z5_log import stats

DIST = Path(__file__).resolve().parents[1]/'dist'
BASE = ('18359b7eb4e1fb0c84aae4a48d18291ac2de8b136600af79e4c3981181cdeae1',
        'ca70114f536ada9b9bd0ac8b25b74feb8d4fdb4f89716102b17e873679158672',
        '5755036f03e29077f39a04540af89bc2e9b1614c6f034fb7837cafa858a67079')
GROUPS = dict(gestures=range(2,10), dragging=(2,4,6,8), down=(8,9), down_drag=(8,), down_release=(9,))


def primary(s):
    return s.partition(MSG)[0].partition('--- kept lines (')[0]


def frames(s):
    rows = {}
    for line in re.findall(r'manet-c30: desk37 p=[1-9] n=\d+ [^\n\r]*? done=\d+', primary(s)):
        x = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if x['n'] in rows or not all(k in x for k in ('p','dt','gap','total','done')):
            raise ValueError('duplicate or incomplete desktop frame')
        rows[x['n']] = x
    return rows


def cadence(records):
    def metrics(phases):
        items = [x for x in records if x['p'] in phases]
        elapsed = sum(x['dt'] for x in items)
        late = [x for x in items if x['dt']>50000]
        return dict(n=len(items), elapsed_us=elapsed,
                    fps=round(len(items)*1e6/elapsed,3) if elapsed else None,
                    dt_us=stats(x['dt'] for x in items), slow=len(late),
                    slow_fraction=len(late)/len(items) if items else None,
                    over_100ms=sum(x['dt']>100000 for x in items),
                    before_submit_fraction=sum(x['gap'] for x in late)/sum(x['dt'] for x in late) if late else None)
    return {name:metrics(phases) for name,phases in GROUPS.items()}


def baseline():
    runs=[]
    for suffix, pin in zip(('','a','b'),BASE):
        path = DIST/f'xnu-var53c37z15b-auto-startup-ram2c-container-t291{suffix}.log'
        b = path.read_bytes()
        if hashlib.sha256(b).hexdigest()!=pin: raise ValueError(path)
        runs.extend(frames(b.decode('utf8',errors='replace')).values())
    return cadence(runs)


def improved(cur, ref):
    # Compare the same physical gesture windows. A faster mean alone cannot
    # outweigh a longer tail or more visible stutters.
    def gain(name):
        a,b=cur[name],ref[name]
        return bool(a['fps'] and a['fps']>b['fps'] and a['dt_us']['p95']<b['dt_us']['p95']
                    and a['slow_fraction']<b['slow_fraction'])
    return gain('gestures') and gain('down')


def desktop(s,r):
    t=primary(s)
    d=dict(verified=False, full_layer_tree=False)
    def one(pattern):
        rows = list(re.finditer(pattern,t))
        if len(rows)!=1: raise ValueError('expected one '+pattern[:30]+f', saw {len(rows)}')
        return rows[0]
    try:
        commit=one(r'manet-z16u: commit api=1 queue=NMV2CommandQueue\b')
        arm=one(r'manet-z16k: armed queue=2 width=828 height=1792 atlas=384x56\b')
        end=one(r'manet-z16k: retired=(\d+) fence=(\d+) surface=(\d+) complete=1\b')
        receipt=one(r'manet-z16u: status=4 state=2 jobs=(\d+) fence=(\d+) surface=(\d+)\b')
        stream=r['stream_with_prime']
        jobs=stream['jobs']
        shown=stream['shown']
        records=frames(t)
        rows=list(re.finditer(r'manet-z16: put=(\d+) f=(\d+) sid=(\d+) spans=(\d+) cpu=(\d+) '
                              r'first=(\d+) use=(\d+) reuse=(\d+) delta=(\d+) keep=(\d+) clear=(\d+)\b',t))
        n=len(jobs)
        if not (0<n<=900 and len(rows)==n==t.count('manet-z16: put=') and n in jobs
                and commit.start()<arm.start()<rows[0].start()<rows[-1].start()<end.start()<receipt.start()
                and tuple(map(int,end.groups()))==(n,0x3800+n,jobs[n]['sid'])
                and end.groups()==receipt.groups()):
            raise ValueError('NativeMetal / GPU / display count, order or fence mismatch')
        selected=cpu=delta=keep=cleared=busy=static=0
        moving=set()
        for i,m in enumerate(rows,1):
            seq,f,sid,count,copied,first,use,reuse,change,retained,reset=map(int,m.groups())
            job,panel=jobs[i],shown[i]
            amount=count*46
            if not (seq==i and use==1 and 1<=count<=448 and copied+count<=1792*18
                    and first<1792*18 and reuse in (0,1) and change<=amount
                    and retained+reset<=amount and reset>=46 and change+retained<=amount
                    and job['f']==panel['f']==f and job['sid']==panel['sid']==sid>0
                    and job['fence']==0x3800+i and job['bad']==job['guard']==panel['bad']==0
                    and panel['used']==i and panel['read']==16):
                raise ValueError(f'unconfirmed desktop result at {i}')
            x=records[f]
            if x['p']==1:continue
            if f-1 not in records or abs(x['done']-records[f-1]['done']-x['dt'])>1:
                raise ValueError(f'missing previous display timestamp for {f}')
            selected+=amount
            cpu+=copied*46
            keep+=retained
            cleared+=reset
            if reuse:
                delta+=change
                if change:
                    busy+=1
                    moving.add(x['p'])
                else:static+=1
        d.update(jobs=n,retired_fence=0x3800+n,panel_samples=16*n,atlas_pixels=selected,
                 cpu_copy_pixels=cpu,retained_pixels=keep,cleared_pixels=cleared,
                 replaced_over_retained=selected-keep-cleared,
                 changed_pixels_during_reuse=delta,active_changed_frames=busy,
                 unchanged_refresh_frames=static,moving_phases=sorted(moving))
        d['verified']=bool(stream['verified'] and selected>keep+cleared and keep and delta
                           and {2,4,6,8}<=moving and r['verified_z15b'])
    except (ValueError,KeyError) as exc:
        d['error']=str(exc)
    return d


def check(text):
    r=z15b(text)
    d=desktop(text,r)
    now=cadence(frames(text).values())
    ref=baseline()
    valid=(d['verified'] and text.count('== PANIC:')==text.count('== PANIC: return_panic:')==1
           and text.rstrip().endswith('== END OF LOG =='))
    r.update(desktop_z16=d,display_cadence=now,reference_z15b=ref,
             functional_z16=valid,verified_z16=bool(valid and improved(now,ref)))
    return r


if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes()
    report=check(raw.decode('utf8',errors='replace'))
    report['log_sha256']=hashlib.sha256(raw).hexdigest()
    if len(sys.argv)>2:
        with Path(sys.argv[2]).open('x',encoding='utf8') as f:
            json.dump(report,f,indent=2)
            f.write('\n')
        for key in ('verified_z15b','functional_z16','verified_z16','desktop_z16','display_cadence'):
            print(key,report[key])
    else:
        print(json.dumps(report,indent=2))
