"""Separate one-off mask replay from stream adoption and native composition."""
import json
import re
import sys
from pathlib import Path
from manet_var53c37x_log import check as stream_check

def replay(s):
    def one(pattern, keys):
        rows=set(re.findall(pattern,s))
        if len(rows)!=1:
            return {}
        return dict(zip(keys.split(),map(int,rows.pop())))
    stage=one(r'manet-y2: stage rc=(-?\d+) err=(\d+) min=(\d+) max=(\d+) ns=(\d+)',
              'rc errno min max ns')
    job=one(r'manet-y2: shadow w=(\d+) h=(\d+) src=(\d+)x(\d+) pixels=(\d+) diff=(\d+) bad=(\d+) tol=(\d+) max=(\d+) guard=(\d+) gpu_ns=(\d+) ref_ns=(\d+)',
            'w h sw sh pixels diff bad tol max guard gpu_ns ref_ns')
    verified=bool(stage and job and stage['rc']==stage['errno']==0 and
                  0<=stage['min']<stage['max']<=255 and
                  [job[k] for k in ('w','h','sw','sh','pixels')]==[256,192,230,176,49152] and
                  job['bad']==job['guard']==0 and job['max']<=job['tol']==2 and
                  job['diff']<=49152 and bool(job['diff'])==bool(job['max']) and
                  job['gpu_ns']>0 and job['ref_ns']==stage['ns']>0 and
                  not re.search(r'manet-y2: (skip|gpu failure|geometry error)',s))
    return dict(stage=stage,job=job,verified=verified)

def check(s):
    report=stream_check(s)
    report['shadow']=replay(s)
    report['verified_z']=report['verified_w'] and report['shadow']['verified']
    return report

if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
