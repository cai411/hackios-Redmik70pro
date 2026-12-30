"""Measure observed presenter affinity transitions and release work."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37n_log import check as previous, distribution


def check(s):
    r = previous(s)
    switches = sorted(set((int(sec)*1000000+int(frac),int(pin),int(age))
                          for sec,frac,pin,age in re.findall(
        r'\[\s*(\d+)\.(\d{6})\]: manet-c30: releaseO pin=(\d) age_us=(\d+)',s)))
    r['presenter_switches'] = switches
    # Console has untimed messages omitted by the filtered timestamp stream.
    r['console_pin_age_us'] = [list(map(int,x)) for x in re.findall(
        r'^manet-c30: releaseO pin=(\d) age_us=(\d+)',s,re.M)]
    lifts = set(int(sec)*1000000+int(frac) for sec,frac in re.findall(
        r'\[\s*(\d+)\.(\d{6})\]: manet-c30: auto37 up=2 ms=\d+ count=26',s))
    if len(lifts)==1:
        up = lifts.pop()
        rows = {}
        for line in re.findall(r'desk37 p=7 n=\d+ [^\r\n]*? done=\d+',s):
            x = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
            if 0 <= x['done']-up < 1300000:
                rows[x['n']] = x
        r['pre_begin_ms'] = distribution([max(0,x['begin']-x['done']+x['dt'])/1000
                                          for x in rows.values() if x['begin']])
        r['partial_draw_ms'] = distribution([x['total']/1000 for x in rows.values()
            if x['k'] and 0<x['px']<4608000 and x['n']%120])
    return r


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
