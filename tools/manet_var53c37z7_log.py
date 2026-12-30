"""Independent device-discovery, kernel-transaction and rendering verdicts."""
import json
import re
from pathlib import Path
import sys
from manet_var53c37z6_log import check as baseline

def discovery(s):
    expected = [
        "manet-z7k: published chip=43051401 source=dt",
        "manet-z7k: open=4147",
        "manet-z7k: method=1 bytes=24",
        "manet-z7k: method=15 bytes=64",
        "manet-z7: es=1 agx=1",
        "manet-z7: open=0",
        "manet-z7: probe=0 query=0 n=24 abi=2 flags=0 max=0:0",
        "manet-z7: info=0 n=64 chip=43051401 gmem=300000 base=0:1000000 trap=1ffff:fffff000 ubwc=4 va_size=0:0",
        "manet-z7: close=0",
    ]
    rows = sorted({l[l.index("manet-z7"):].strip() for l in s.splitlines()
                   if "manet-z7:" in l or "manet-z7k:" in l})
    return dict(rows=rows,missing=sorted(set(expected)-set(rows)),
                client_ok=set(expected[4:])==set(r for r in rows if r.startswith("manet-z7:")),
                verified=set(rows)==set(expected))

def ring_positions(batches, jobs):
    # c32 calibrates once, then uses six 75-word tiles per live batch.
    # u_run consumes three 77-word blend tests before the v_run stream.
    start = 382 + (1 + 6*batches)*75 + 3*77
    head, wraps = start, []
    for n in range(1, jobs+1):
        if head >= 7900:
            wraps.append((n, head))
            head = 382
        head += 77
    return start, wraps, head


def timing_and_ring(s, d):
    """Diagnostics only. Never override the original eight-batch or warm-up gates."""
    stream = d['stream_with_prime']
    jobs = stream['jobs']
    down = d['onset']['down']
    delay = (jobs[1]['kick']//1000-int(down[0][2])
             if 1 in jobs and len(down)==1 else None)
    result = dict(first_kick_minus_down_us=delay, pre_down_frames=len(stream['prime_frames']),
                  ring_positions_match=False)
    done = set(re.findall(r'c32 done=(\d+) restored=382\b', s))
    if len(done)!=1 or not jobs:
        return result
    count = int(done.pop())
    if not 1<=count<=8:
        return result
    start, wraps, end = ring_positions(count,len(jobs))
    tiles = {(int(i),int(pos)) for i,pos in re.findall(
        r'c32 tile=(\d+) frame=\d+ group=\d+ fence=0x[0-9a-f]+ pos=(\d+) guard=0\b',s)}
    batches = {int(i) for i in re.findall(r'c32 batch=(\d+) frame=',s)}
    blends = d['blend']['modes']
    result.update(live_batches=count, expected_start=start, expected_wraps=wraps,
                  expected_stop=end, ring_positions_match=(
        batches==set(range(1,count+1))
        and tiles=={(i,382+75*(i+1)) for i in range(1+6*count)}
        and set(blends)=={0,1,2} and all(x['live']==count for x in blends.values())
        and set(jobs)==set(range(1,len(jobs)+1))
        and stream['wraps']==wraps and stream['stop']==[(str(len(jobs)),str(end),'1')]))
    return result


def check(s):
    d=baseline(s)
    d['discovery_z7']=discovery(s)
    d['timing_and_ring_z7']=timing_and_ring(s,d)
    return d

if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
