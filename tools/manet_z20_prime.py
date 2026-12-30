"""Recognize a z20 early prime only with matching live readiness records."""
import re

def valid_prime(text, ms, due):
    marker = 'manet-z20: ready prime '
    if marker not in text:
        return 0 < due-ms <= 100
    if text.count(marker) != 1 or not 0 < due-ms <= 3000:
        return False
    before, after = text.split(marker)
    row = re.match(r'plan=(\d+) ms=(\d+) due=(\d+)\r?\n', after)
    if not row or not before.endswith('\n'):
        return False
    plan, observed, target = map(int,row.groups())
    armed = re.findall(r'^manet-c30: auto37 armed=(\d+) reader=1\r?$',before,re.M)
    live = re.findall(r'^manet-z4: ready at=(\d+)\r?$',before,re.M)
    queue = re.findall(r'^manet-z16k: armed queue=2 width=828 height=1792 atlas=384x56\r?$',before,re.M)
    return (len(armed)==len(live)==len(queue)==1 and
            241000<=int(armed[0])<=ms and plan==max(244000,int(armed[0])+2000) and
            observed==ms and target==due==(plan if ms<plan else ms+100) and
            ms<plan+1500 and 'manet-z4a: prime ' not in before and
            f'manet-z4a: prime ms={ms} due={due} at=' in after)
