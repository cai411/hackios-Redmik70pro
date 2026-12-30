"""Analyze a recorded z16f1 log without connecting to a device."""
import argparse
import json
import re
from pathlib import Path
from hashlib import sha256
from manet_var53c37z16f_log import check as prior, require, primary, DEFAULT_DIR
from manet_var53c37z16_log import frames

PREPARE='polls read bytes io open enter active'.split()
PROBE='start load loaded init device queue commit returned'.split()
BYTES=1605107


def stage(text,tag,fields):
    prefix='manet-z16f1: '+tag+' '
    pattern=prefix+' '.join(k+r'=(\d+)' for k in fields)+r'(?=\r?\n|$)'
    rows=re.findall(pattern,text)
    require(text.count(prefix)==len(rows)==1,'missing or repeated '+tag)
    return dict(zip(fields,map(int,rows[0])))


def startup(text):
    result=dict(verified=False)
    try:
        main=primary(text)
        h=stage(main,'start',PREPARE)
        result.update(preparation=h,prefetched=bool(h['read'] and h['bytes']==BYTES))
        require(1<=h['polls']<=580 and h['read']<=1 and h['bytes']<=BYTES and
                (h['read'] or not(h['bytes'] or h['io'])) and
                (not h['read'] or h['polls']>16) and 0<h['open']<=h['enter'],
                'invalid preload or window counters')
        x=stage(main,'probe',PROBE)
        result['timestamps_us']=x
        require(h['active']==1,'queue unavailable')
        times=[h['open'],h['enter']]+[x[k] for k in PROBE]
        require(times==sorted(times),'startup timestamps out of order')
        require(x['commit']<x['returned'],'present did not span display window')
        result['duration_us']={k:b-a for k,a,b in zip(
            ('dispatch','pre_probe','discovery','dlopen','resolve_and_ffi',
             'device_init','registry_and_queue','queue_gate','present_until_return'),times,times[1:])}
        result['open_to_commit_us']=x['commit']-h['open']
        prime=re.findall(r'manet-z4a: prime ms=\d+ due=\d+ at=(\d+)',main)
        require(len(prime)==1 and x['commit']<=int(prime[0])<x['returned'],
                'no verified prime in present interval')
        result['commit_lead_us']=int(prime[0])-x['commit']
        result['verified']=True
    except (ValueError,KeyError) as exc:
        result['error']=str(exc)
    return result


def check(text,directory=DEFAULT_DIR):
    r=prior(text,directory)
    diagnostic=startup(text)
    u=r['transport_z16e'].get('client',{})
    stable=bool(r['service_z16f']['verified'] and not u.get('failed',1)
                and r['batch_z16e'].get('totals',{}).get('pending')==0)
    ok=bool(r['functional_z16f'] and diagnostic['verified'] and stable)
    r.update(startup_z16f1=diagnostic,transport_clean_z16f1=stable,
             functional_z16f1=ok,verified_z16f1=ok and r['performance_z16f'])
    return r


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    data=args.log.read_bytes()
    r=check(data.decode('utf8','replace'))
    r['log_sha256']=sha256(data).hexdigest()
    with args.output.open('x',encoding='utf8') as f:
        json.dump(r,f,indent=2);f.write('\n')
    for k in ('log_sha256','startup_z16f1','functional_z16f1','transport_clean_z16f1','gain_z16f',
              'verified_z16f1','display_cadence'):
        print(k,r[k])
