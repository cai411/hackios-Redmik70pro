"""Reconcile A2D work, CA sampling and the legacy CPU counters independently."""
from pathlib import Path
from hashlib import sha256
import json,re
from manet_var53c37z20d_log import primary,live_transcript
from manet_z22_session import DIST,RUN

def one(main,prefix,fields):
    lines=[line for line in main.splitlines() if line.startswith(prefix)]
    if len(lines)!=1:
        raise ValueError((prefix,len(lines)))
    text=lines[0][len(prefix):]
    keys=fields.split()
    signed={'y','top'} if prefix.startswith('manet-ca22c: sample=') else set()
    found=re.fullmatch(' '.join(k+(r'=(-?\d+)' if k in signed else r'=(\d+)') for k in keys),text)
    if not found:
        raise ValueError(lines[0])
    return dict(zip(keys,map(int,found.groups())))

def analyze(main):
    k=one(main,'manet-c30: CA22 k ','submitted done timeout pixels')
    groups=[]
    errors=[]
    def check(ok,reason):
        if not ok:errors.append(reason)
    u=one('\n'.join(line for line in main.splitlines() if line.startswith('manet-ca22: sent=')),
          'manet-ca22: ','sent done failed errno seq pixels peak stage_us io_us')
    check(k['done']<=k['submitted']<=u['sent']<=96,'request count')
    check(k['timeout']<=k['submitted'] and k['done']+k['timeout']>=k['submitted'],'retirement')
    check(u['done']<=k['done'] and u['sent']==u['done']+u['failed'],'response count')
    check(u['done']<=u['seq']<=k['submitted'],'fence sequence')
    check(828*u['done']<=u['pixels']<=k['pixels']<=828*1792*k['done'],'output size')
    check(k['pixels']%828==0 and u['pixels']%828==0,'width')
    check(u['peak']<=2,'sampled channel error')
    for i,prev in enumerate((0,8,9)):
        q=one(main,f'manet-ca22: group={i} ',
            'seen wide busy invalid waiting ready miss stale audit bad gpu reuse copy')
        check(q['ready']==q['audit']+q['gpu']+q['reuse']+q['copy'],f'group {i} return count')
        check(q['ready']<=q['wide']<=q['seen'] and
              sum(q[t] for t in ('ready','busy','invalid','waiting','miss','stale'))<=q['seen'],
              f'group {i} calls')
        check(not q['bad'],f'group {i} audit')
        # Handled and audited rows leave the callback ahead of the CPU bucket.
        rows=re.findall(rf'^manet-z16d: row {prev} 0 5 6 ((?:\d+ ){{8}}\d+)\r?$',main,re.M)
        check(len(rows)<=1,f'group {i} duplicate CPU counter')
        legacy=list(map(int,rows[0].split())) if rows else [0]*9
        calls,verify,bad,wins,fast,px,skipped,orig,opt=legacy
        check(not bad and calls+q['ready']==q['seen'],f'group {i} CPU reconciliation')
        check(verify+fast<=calls and 513*fast<=px<=1024*fast,f'group {i} fast count')
        q.update(cpu_calls=calls,cpu_pixels_fast=px,reference_trials=verify,
                 gpu_first_pixels=q['gpu']*828,copy_pixels=q['copy']*828,
                 reuse_pixels=q['reuse']*828,audited_pixels=q['audit']*828,
                 cpu_wide_pixels=828*(q['wide']-q['gpu']-q['copy']-q['reuse']),
                 gpu_first_fraction=q['gpu']/q['wide'] if q['wide'] else None,
                 matched_fraction=(q['gpu']+q['reuse']+q['copy'])/q['wide'] if q['wide'] else None)
        groups.append(q)
    first=sum(q['gpu_first_pixels'] for q in groups)
    adopted=sum(q['copy_pixels']+q['gpu_first_pixels'] for q in groups)
    check(adopted<=u['pixels'],'new output used more than once')
    check(sum(q['audit'] for q in groups)>=4 or not adopted,'missing calibration')
    check(not sum(q['ready'] for q in groups) or u['done']>0,'no device result')
    shape=[line for line in main.splitlines() if line.startswith('manet-ca22: shape=')]
    return dict(kernel=k,client=u,groups=groups,geometry=shape,errors=errors,
                gpu_first_pixels=first,first_including_copies=adopted,
                reused_pixels=sum(q['reuse_pixels'] for q in groups),
                audit_pixels=sum(q['audited_pixels'] for q in groups),
                observed_sampling=not errors and first>0)

if __name__=='__main__':
    data=(DIST/f'xnu-{RUN}.log').read_bytes()
    result=analyze(primary(live_transcript(data.decode('utf8','replace'))[0]))
    result['raw_sha256']=sha256(data).hexdigest()
    out=DIST/'desktop-z22-projection.json'
    out.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(out)
    print(json.dumps(result,indent=2))
    if result['errors']:raise SystemExit(1)
