"""Classify adjacent self-RPCs; never infer a server error from a missing reply."""
import re,json,sys
from pathlib import Path
from manet_var53c37i_log import check as previous
def check(s):
    r=previous(s)
    keys='pid i id size result valid transport at'.split()
    matches=re.findall('rpc37 '+' '.join(k+r'=(\d+)' for k in keys),s)
    rows=sorted(set(tuple(map(int,x)) for x in matches),key=lambda x:x[1])
    r['rpc']=[dict(zip(keys,x)) for x in rows]
    pairs=[]
    used=set()
    for a,b in zip(r['rpc'],r['rpc'][1:]):
        if not (a['pid']==b['pid'] and b['i']==a['i']+1
          and a['id']==70026 and a['size']==56 and b['id']==70126 and b['size'] in (36,44)
          and a['at']<=b['at'] and b['valid'] in (0,1)):continue
        used.update([a['i'],b['i']])
        state=('send_error' if a['transport'] or b['transport'] else 'server_error' if b['result']
               else 'nonzero_id' if b['size']==44 and b['valid'] else 'missing_id')
        pairs.append(dict(i=a['i'],state=state,code='0x%08x'%b['result'],ms=(b['at']-a['at'])/24000))
    r['rpc_pairs']=pairs
    r['rpc_unpaired']=[x for x in r['rpc'] if x['i'] not in used]
    r['rpc_balanced']=bool(rows and len(pairs)*2==len(rows) and [x[1] for x in rows]==list(range(len(rows))))
    r['early']=list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(r'early37 client=(\d+) main=(\d+) elapsed_us=(\d+)',s)))
    req=[x for x in r['rpc'] if x['id']==70026]
    regs=r['registration']
    offsets=[x['at']/24000-y['age'] for x,y in zip(req,regs)]
    if offsets:
        r['start_spread_ms']=max(offsets)-min(offsets)
    r['touch_alignment']=bool(regs and len(req)>=len(regs) and len(pairs)>=len(regs)
        and [x['n'] for x in regs]==list(range(1,len(regs)+1))
        and r.get('start_spread_ms',1000)<2
        and all(x['pid']==y['pid'] and x['i']==p['i'] and p['ms']<=y['us']/1000+0.1
                and (p['state']=='nonzero_id')==bool(y['made'])
                for x,y,p in zip(req,regs,pairs)))
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
