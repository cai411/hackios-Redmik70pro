"""Check z16e real long-row sampling, timeline, GPU handoff and both cadence baselines."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re

from manet_var53c37z16_log import DIST, primary, frames, cadence, improved
from manet_var53c37z16b_log import check as previous, DEFAULT_DIR
from manet_var53c37z16d_log import batches, require, drag_gain

D_HASH = '1ef9003ddf4c0f378c06ab16ded3a60d479aec82c283a077975cc7a744ad0325'


def isolated(name):
    """Extend the z16d schema locally. Keep its original validators intact."""
    spec = importlib.util.spec_from_file_location(name+'_e', Path(__file__).with_name(name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sampler = isolated('manet_var53c37z16d_log')
sampler.LENGTHS += ((257,512),(513,1024),(1025,2048))
timing = isolated('manet_z16d_waits')
timing.RELEASES = (2,3,5,7,9)
io_fields = 'idle invalid busy order accepted missing split'.split()
poll_fields = 'poll probes valid failed first last reads rxerr thread state'.split()


def reference():
    path = DIST/'xnu-var53c37z16d-auto-startup-ram2c-container-t291a.log'
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==D_HASH, 'unexpected z16d log')
    return cadence(frames(raw.decode('utf8','replace')).values())


def rows(text):
    result = sampler.rows(text)
    if not result['verified']:
        return result
    result['long_rows'] = {}
    long = [a for a in result['rows'] if a['bucket']>=5]
    if any(a['kind']!=0 or a['mode']!=5 for a in long):
        result.update(verified=False,error='unexpected extended kernel')
        return result
    for name, phases in [('drag',(8,)),('release',(9,)),('down',(8,9)),('all',(0,8,9))]:
        items=[a for a in long if a['group'] in phases]
        d={k:sum(a[k] for a in items) for k in sampler.ROW[4:]+['skip']}
        d['fraction']=d['fast']/d['calls'] if d['calls'] else None
        result['long_rows'][name]=d
    result['long_used']=all(result['long_rows'][k]['fast']>0 for k in ('drag','release'))
    return result


def one(text,prefix,fields):
    key='manet-z16e: '+prefix+fields[0]+'='
    pattern='manet-z16e: '+prefix+' '.join(k+r'=(\d+)' for k in fields)+r'(?=\r?\n|$)'
    matches=re.findall(pattern,text)
    require(text.count(key)==len(matches)==1, 'missing or duplicate '+key)
    return dict(zip(fields,map(int,matches[0])))


def transport(text,batch):
    result=dict(verified=False)
    try:
        t=primary(text)
        k=one(t,'io ',io_fields)
        u=one(t,'',poll_fields)
        result.update(kernel=k,client=u)
        b=batch['totals']
        arr=batch['batches']
        require(0<k['accepted']==b['queued']==b['drained']<=u['reads'] and
                k['missing']==sum(a['count']==0 for a in arr) and
                k['split']<=sum(a['count']==1 for a in arr) and
                k['missing']+k['split']<=b['dropped']<=2*k['missing']+k['split'],
                'submission or retirement counters')
        require(not (k['invalid'] or k['order'] or u['rxerr']) and
                u['probes']>=u['valid']>=b['captured'] and
                u['failed']>=k['idle']+k['busy'] and u['poll']>=u['failed']+b['queued'] and
                bool(u['failed'])==bool(u['first'])==bool(u['last']) and u['state']!=4,
                'worker validation')
        require(batch['verified'] and batch['paired'], 'no validated pair')
        result['verified']=True
    except (ValueError,KeyError) as exc:
        result['error']=str(exc)
    return result


def first_gesture(text,trace):
    result=dict(verified=False)
    try:
        info=one(primary(text),'link ','start first last ticks peak end'.split())
        result['link']=info
        ev=trace['phases']['2']['event']
        up=trace['phases']['3']['event']
        next_down=trace['phases']['4']['event']
        result['notify_delay_us']=info['start']-ev['end']
        result['first_callback_us']=info['first']-ev['end']
        result['first_changed']=trace['phases']['2']['from_dispatch_end']
        require(info['ticks']>1 and ev['end']<=info['start']<=info['first']<up['end']
                and info['first']<info['last']<=info['end']<next_down['posted'],
                'display link outside first gesture')
        result['verified']=True
    except (ValueError,KeyError,TypeError) as exc:
        result['error']=str(exc)
    return result


def performance(now,old,d):
    return dict(z15b=improved(now,old),z16d=improved(now,d))


def check(text,directory=DEFAULT_DIR):
    report=previous(text,directory)
    samples=rows(text)
    gpu=batches(text,report)
    service=transport(text,gpu)
    trace=timing.analyze(text)
    gesture=first_gesture(text,trace)
    d=reference()
    now=report['display_cadence']
    better=performance(now,report['reference_z15b'],d)
    ok=bool(report['functional_z16b'] and samples['verified'] and samples.get('long_used')
            and service['verified'] and trace['verified'] and gesture['verified'])
    report.update(sampler_z16e=samples,batch_z16e=gpu,transport_z16e=service,
                  waits_z16e=trace,first_z16e=gesture,reference_z16d=d,
                  gain=better,performance_z16e=all(better.values()),drag_gain_z16c=drag_gain(now),
                  functional_z16e=ok,verified_z16e=ok and all(better.values()))
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    data=args.log.read_bytes()
    result=check(data.decode('utf8','replace'))
    result['log_sha256']=hashlib.sha256(data).hexdigest()
    with args.output.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    for k in ('functional_z16','functional_z16b','functional_z16e','performance_z16e','gain','verified_z16e'):
        print(k,result[k])
    for k in ('desktop_z16','profile_z16b','sampler_z16e','batch_z16e','transport_z16e','waits_z16e','first_z16e'):
        v=result[k]
        print(k,v.get('error') or v.get('errors') or v.get('totals') or v['verified'])
    for k in ('gestures','down','down_drag','down_release'):
        print(k,result['display_cadence'][k])
