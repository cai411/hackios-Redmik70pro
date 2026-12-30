"""Short per-swap log from the real framebuffer. Exclude manual window from gestures."""
import re
from manet_var53c37z20a9_log import check as prior,primary,live_transcript
from manet_var53c37z20d_log import desktop

def measure(main,*,trace=None):
    compact=[]
    live=[]
    malformed=0
    for line in re.findall(r'manet-c30: D31 ([^\r\n]+)',main):
        if not re.fullmatch(r'\d+(?: \d+){25}',line):
            malformed+=1
            continue
        words=list(map(int,line.split()))
        phase=words[0]
        r=dict(zip('f s m l n e px c t g w b v d r bad h err'.split(),words[1:19],strict=True))
        total,dt,gap,pick,begin,end,done=words[19:]
        if not (0<=phase<=9 and r['f'] and 0<begin<=end<=done and total<=done-end+1
                and pick<=done-end+1 and gap<=dt+1):
            malformed+=1
            continue
        if phase==0:
            live.append(r)
        else:
            compact.append((r,dict(n=r['f'],p=phase,total=total,dt=dt,gap=gap,begin=begin,
                                  end=end,done=done,px=r['px'],pick=pick)))
    result=desktop(main,compact)
    result['malformed']=malformed
    saved=re.findall(r'manet-c30: D32 records=(\d+) lost=(\d+)',main)
    result['snapshot']=saved
    records=[s for _,s in compact]
    timing_ok=all(abs(max(0,s['end']-s['done']+s['dt'])-s['gap'])<=1
                  and s['total']+s['pick']<=s['done']-s['end']+1 for s in records)
    result['all_logged']=bool(saved==[(str(len(compact)+len(live)),'0')] and not malformed and
        timing_ok and result['retained']['samples']==len(records) and result['retained'].get('contiguous') and
        all(a['n']<b['n'] for a,b in zip(records,records[1:])) and not result['errors'] and
        all(p['samples'] and p['contiguous'] for p in result['phases'].values()))
    if trace is not None and result['all_logged']:
        trace.extend(compact)
    retired=re.findall(r'manet-c30: free31 jobs=(\d+) elapsed=(\d+) pos=(\d+)',main)
    confirmed=[r for r in live if 900<r['n']<=1800 and r['e']==0x3800+r['n'] and r['m']==1
               and r['v']==143 and r['d']<=1+r['l'] and 0<r['r']<=16 and not r['bad'] and not r['err']
               and 0<r['px']<=4608000 and 0<r['g']<=r['w']+1 and r['s'] and 1<=r['l']==r['c']<=4]
    repeated=sum(r['m']==2 and not r['err'] and not r['px'] for r in live)
    result['manual']=dict(rows=len(live),retired=retired,verified=len(confirmed),
        whole=sum(r['px']==4608000 for r in confirmed),read_pairs=sum(r['r'] for r in confirmed),
        multi=sum(r['l']>1 for r in confirmed),bad=sum(r['bad'] for r in live),
        unconfirmed=len(live)-len(confirmed)-repeated,
        job_count_ok=len(retired)==1 and int(retired[0][0])==len(confirmed),
        grid_hashes=len({r['h'] for r in confirmed}),
        maxerr=max((r['d'] for r in confirmed),default=None),
        duplicates=repeated,failures=sum(bool(r['err']) for r in live),
        sequence=bool(confirmed) and [r['n'] for r in confirmed]==list(range(901,901+len(confirmed))),
        detached='manet-c30: live31 reset=1 drain=1 detached=1' in main)
    return result

def check(raw):
    result=prior(raw)
    result['desktop_z20e']=measure(primary(live_transcript(raw.decode('utf8','replace'))[0]))
    return result
