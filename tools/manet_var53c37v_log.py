"""Join GPU retirements, snapshot acceptance and panel-memory readback."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37r_log import fields
from manet_var53c37u_log import check as previous


def trace(s, *, extended=False, allow_prime=False):
    def collect(pattern, key='n'):
        result = {}
        for line in re.findall(pattern, s):
            x = fields(line)
            if result.setdefault(x[key], x) != x:
                raise ValueError('conflicting frame records')
        return result

    jobs = collect(r'mixV n=\d+ f=\d+ sid=\d+ slot=\d+ fence=\d+ bg=\d+ out=\d+ changed=\d+ bad=\d+ guard=\d+ kick=\d+ retired=\d+ ready=\d+')
    shown = collect(r'showV n=\d+ f=\d+ sid=\d+ used=\d+ read=\d+ bad=\d+ take=\d+ done=\d+')
    frames = collect(r'desk37 p=[1-9] n=\d+ [^\r\n]*? done=\d+')
    stops = set(re.findall(r'stopV completed=(\d+) head=(\d+) safe=(\d+)',s))
    limit = 21504 if extended else 8192
    phases = range(2,10) if extended else (3,)
    faults, missed, accepted = [], [], []
    prior = 0
    reused = 0
    last = {}
    for n,x in sorted(jobs.items()):
        slot = x['slot']
        if (x['f'] <= prior or not x['sid'] or slot != ((n-1)&1) or x['fence'] != 0x3800+n
                or x['kick'] <= last.get(slot,0) or not x['kick'] < x['retired'] <= x['ready']
                or x['bad'] or x['guard'] or not 0 < x['changed'] <= limit):
            faults.append(n)
        if n > 2:
            earlier = shown.get(n-2)
            if not earlier or earlier['done']*1000 >= x['kick']:
                faults.append(n)
            else:
                reused += 1
        last[slot] = x['ready']
        prior = x['f']
        panel = shown.get(n)
        if not panel or not panel['used']:
            missed.append(n)
            continue
        frame = frames.get(x['f'], {})
        valid_phase = frame.get('p') in phases or (allow_prime and extended and frame.get('p')==1)
        if (not valid_phase or frame.get('k') != 1 or panel['f'] != x['f'] or panel['sid'] != x['sid'] or panel['used'] != n
                or panel['read'] != 16 or panel['bad'] or panel['done'] != frame.get('done')
                or not x['ready']//1000 <= panel['take'] <= panel['done']):
            faults.append(n)
        else:
            accepted.append(n)
    seq = set(range(1,41))
    backgrounds = len({x['bg'] for x in jobs.values()})
    results = len({x['out'] for x in jobs.values()})
    skipped = sum(max(0,jobs[n]['f']-jobs[n-1]['f']-1) for n in jobs if n-1 in jobs)
    ok = (set(jobs)==set(shown)==seq and not faults and not missed and not skipped
          and backgrounds>1 and results==40 and stops=={('40','7368','1')})
    extra = {}
    if extended:
        wraps = {(int(n),int(pos)) for n,pos in re.findall(r'wrapW seq=(\d+) from=(\d+) head=382\b',s)}
        expected = set()
        head = 4288
        for n in range(1,len(jobs)+1):
            if head >= 7900:
                expected.add((n,head))
                head = 382
            head += 77
        per_phase = {}
        for phase in phases:
            rows = [r for r in frames.values() if r['p']==phase]
            used = [n for n in accepted if frames[jobs[n]['f']]['p']==phase]
            per_phase[phase] = dict(frames=len(rows), used=len(used),
                late=sum(r['dt']>50000 for r in rows), peak=max((r['dt'] for r in rows),default=None))
        # An uninterrupted job sequence can start late. Count all recorded swaps,
        # including ones for which no request reached the GPU.
        targets = {n for n,r in frames.items() if r['p'] in phases}
        submitted = {r['f'] for r in jobs.values()}
        taken = {jobs[n]['f'] for n in accepted}
        first = min(submitted, default=None)
        gaps = sorted(targets - taken)
        if allow_prime:
            extra_prime = sorted(taken - targets)
            if any(f>=min(targets,default=0) for f in extra_prime):
                faults.append('late prime')
        extra = dict(wraps=sorted(wraps), phases=per_phase, coverage=dict(
            recorded=len(targets), used=len(targets & taken), first_submit_frame=first,
            before_first=sum(f < first for f in gaps) if first is not None else None,
            uncovered=[dict(frame=f, phase=frames[f]['p'], k=frames[f].get('k'),
                            submitted=f in submitted) for f in gaps]))
        if allow_prime:
            extra['prime_frames']=extra_prime
        ok = (set(jobs)==set(shown)==set(range(1,len(jobs)+1)) and 1<len(jobs)<=900
              and all(p['frames']==p['used']>0 for p in per_phase.values())
              and backgrounds>1 and results>1 and not faults and not missed and not skipped
              and wraps==expected and stops=={(str(len(jobs)),str(head),'1')})
    return dict(**extra, verified=ok, reused_after_display=reused, jobs=jobs, shown=shown, accepted=len(accepted), missed=missed,
                faults=faults, skipped=skipped, backgrounds=backgrounds, outputs=results, stop=sorted(stops))


def check(s):
    result = previous(s)
    result['stream'] = trace(s)
    result['verified_v'] = result['verified_u'] and result['stream']['verified']
    return result


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
