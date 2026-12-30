"""Compare main-queue timing with snapshots of the service port in backboardd."""
import re,json,sys
from pathlib import Path
from manet_var53c37g_log import check as base
def check(s):
    r=base(s)
    def rows(pat):
        return list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(pat,s)))
    r['timing']=rows(r'timing37 main_us=(\d+) gate_us=(\d+)')
    snap=r'(-?\d+),(-?\d+),(-?\d+),(\d+),(\d+)'
    ports=rows(r'port37 n=(\d+) before='+snap+' scheduled='+snap+' after='+snap+r' client_us=(\d+) span_us=(\d+)')
    r['ports']=[dict(n=x[0],before=x[1:6],scheduled=x[6:11],after=x[11:16],client_us=x[16],span_us=x[17]) for x in ports]
    r['probe_complete']=bool(len(r['timing'])==1 and ports and [x[0] for x in ports]==list(range(1,len(ports)+1))==[x['n'] for x in r['registration']])
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
