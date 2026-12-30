"""Compare a single z16c RAM run with pinned z15b and the z16b joint gate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from manet_var53c37z16b_log import check as previous, DEFAULT_DIR
from manet_var53c37z16_log import primary, improved

FIELDS='calls verify bad fast pixels skip orig opt'.split()
NAMES=('projected_bgra','inner_bgra','edge_bgra','inner_a8','edge_a8','color_matrix')
PATTERN=r'manet-z16c: group=(\d+) kind=(\d+) '+r' '.join(k+r'=(\d+)' for k in FIELDS)+r'\b'


def rows(text):
    s=primary(text)
    result=dict(verified=False, rows=[], groups={})
    if re.findall(r'manet-z16c: renderer=(\d+)\b',s)!=['127']:
        result['error']='missing, duplicated or partial renderer initialization'
        return result
    result['renderer']=127
    expected={(g,k) for g in (0,8,9) for k in range(6)}
    errors=[]
    for record in re.findall(PATTERN,s):
        g,k,*values=map(int,record)
        if (g,k) not in expected:
            errors.append(f'unexpected group/kind {g}/{k}')
            continue
        expected.remove((g,k))
        a=dict(zip(FIELDS,values))
        result['rows'].append(dict(group=g,kind=k,name=NAMES[k],**a))
        if (a['calls']!=a['verify']+a['fast']+a['skip'] or a['bad'] or
                a['pixels']%(4 if k==5 else 8) or not 16*a['fast']<=a['pixels']<=256*a['fast'] or
                (a['fast'] and (a['verify']<32 or not a['orig'] or not a['opt']))):
            errors.append(f'inconsistent or mismatched row {g}/{k}')
    if expected or s.count('manet-z16c: group=')!=18: errors.append('incomplete row counters')
    for name,phases in [('gestures_2_7',(0,)),('down_drag',(8,)),('down_release',(9,)),
                        ('down',(8,9)),('gestures',(0,8,9))]:
        result['groups'][name]={}
        for label,keys in [('sampler',range(5)),('matrix',(5,))]:
            parts=[r for r in result['rows'] if r['group'] in phases and r['kind'] in keys]
            a={f:sum(r[f] for r in parts) for f in FIELDS}
            a['paired_tick_ratio']=a['orig']/a['opt'] if a['opt'] else None
            result['groups'][name][label]=a
        if name in ('down_drag','down_release') and not result['groups'][name]['sampler']['pixels']:
            errors.append('no actual accelerated samples in '+name)
    result['verified']=not errors
    if errors: result['errors']=errors
    return result


def check(text,directory=DEFAULT_DIR):
    report=previous(text,directory)
    evidence=rows(text)
    gain=improved(report['display_cadence'],report['reference_z15b'])
    report.update(sampler_z16c=evidence,improved_z15b=gain,
                  functional_z16c=bool(report['functional_z16b'] and evidence['verified']),
                  verified_z16c=bool(report['verified_z16b'] and evidence['verified'] and gain))
    return report


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',nargs='?',type=Path)
    cli.add_argument('--cache',type=Path,default=DEFAULT_DIR)
    args=cli.parse_args()
    raw=args.log.read_bytes()
    r=check(raw.decode('utf8','replace'),args.cache)
    r['log_sha256']=hashlib.sha256(raw).hexdigest()
    if args.output:
        with args.output.open('x',encoding='utf8') as f:
            json.dump(r,f,indent=2); f.write('\n')
        for key in ('functional_z16','functional_z16b','functional_z16c','improved_z15b','verified_z16c'):
            print(key,r[key])
        for k in ('gestures','down','down_drag','down_release'):
            v=r['display_cadence'][k]
            print(k,v['fps'],v['dt_us'],v['slow'],v['slow_fraction'])
        print('blend',r['blend_z16b'])
        print('profile',r['profile_z16b'].get('error','OK'))
        a=r['sampler_z16c']
        print('sampler',a.get('errors') or a.get('error') or a['groups']['down'])
    else:
        print(json.dumps(r,indent=2))
if __name__=='__main__':main()
