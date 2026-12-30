"""Separate creation, callback, opening and read scheduling outcomes."""
import re,json,sys
from pathlib import Path
from manet_var53c37e_log import check as base
def check(s):
    r=base(s)
    def rows(pat):
        return list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(pat,s)))
    keys='pid n type list page usage props errno us made open age queue'.split()
    reg=rows('reg37 '+' '.join(k+r'=(-?\d+)' for k in keys))
    r['registration']=[dict(zip(keys,x)) for x in reg]
    r['reg_complete']=bool(reg and [x[1] for x in reg]==list(range(1,len(reg)+1))
        and all(x[0]==reg[0][0] and x[9]>=x[10] and not x[10] for x in reg[:-1])
        and reg[-1][9]==reg[-1][10]==1 and 'reg_error=' not in s)
    r['schedule']=rows(r'sched37 slept=(\d+) late=(\d+) peak=(\d+) sum=(\d+) queued=(\d+) late=(\d+) peak=(\d+) sum=(\d+)')
    if r['schedule']:
        last=r['schedule'][-1]
        for name,(n,late,peak,total) in [('sleep',last[:4]),('queued',last[4:])]:
            r[name]=dict(n=n,late=late,peak_ms=peak/1000,mean_ms=total/1000/n if n else None)
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
