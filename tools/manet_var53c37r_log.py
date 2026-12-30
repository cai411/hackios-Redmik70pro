"""Compare successive SwapBegin samples only for the same submitting thread."""
from pathlib import Path
import json
import re
import sys
from manet_var53c37q_log import check as previous


def fields(line):
    return {key:int(value) for key,value in re.findall(r'(\w+)=(\d+)', line)}


def check(s):
    report = previous(s)
    switches = sorted(set((int(at)//24, int(enabled), int(load))
        for enabled,load,at in re.findall(r'expandR all=(\d) least=(\d+) at=(\d+)', s)))
    report['recommendations'] = switches
    samples = {}
    for line in re.findall(r'submitR id=\d+ [^\r\n]*? pri=\d+', s):
        t = fields(line)
        if samples.setdefault((t['id'],t['at']),t) != t:
            raise ValueError('conflicting submit samples')
    ends = {}
    for line in re.findall(r'endR id=\d+ [^\r\n]*? cpu=\d+', s):
        end = fields(line)
        if ends.setdefault(end['id'], end) != end:
            raise ValueError('conflicting end samples')
    report['end_samples'] = ends
    rows = {}
    for line in re.findall(r'desk37 p=[2-7] n=\d+ [^\r\n]*? done=\d+', s):
        x = fields(line)
        before = max(0,x['begin'] - x['done'] + x['dt'])
        sample = samples.get((x['id'],x['begin']))
        if not sample and x["id"] not in ends and x['dt'] <= 50000 and before < 24000:
            continue
        row = dict(phase=x['p'], n=x['n'], dt=x['dt'], before=before, sample=sample, end=ends.get(x['id']))
        if sample:
            gap, ready, cpu = (sample[k] for k in ('gap','runnable','cpu'))
            if sample['same'] and cpu <= ready + 5 and ready <= gap + 5:
                row.update(blocked=max(0,gap-ready), queued=max(0,ready-cpu), cpu=cpu)
            row['all_cores'] = next((v for at,v,_ in reversed(switches) if at<=x['begin']),0)
        rows[x['n']] = row
    report['submit_intervals_us'] = sorted(rows.values(), key=lambda row:-row['before'])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')), indent=2))
