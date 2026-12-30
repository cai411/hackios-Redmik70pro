"""Conservative counts of observed CA operations. Every pipeline stage counts
its own output pixels. Do not interpret these as screen pixels or time."""
import json, re, sys
from pathlib import Path
from hashlib import sha256
from manet_var53c37z20d_log import primary,live_transcript
from manet_z22_profile import analyze as old, DIST
from manet_z22a_profile import analyze as stripe

def require(ok):
    if not ok:raise ValueError('Missing or inconsistent CPU counter')

def cpu_stages(main):
    g=[dict(sample=0,matrix=0,half=0,sdf=0,blend_variable=0) for _ in range(3)]
    def group(phase):return g[(0,8,9).index(phase)]
    def get(rows,fields):
        values=[list(map(int,r.split())) for r in rows]
        require(all(len(v)==fields for v in values))
        return values
    dr=get(re.findall(r'^manet-z16d: row ([0-9 ]+)\r?$',main,re.M),13)
    fr=get(re.findall(r'^manet-z16f: op ([0-9 ]+)\r?$',main,re.M),16)
    require(re.findall(r'^manet-z16d: renderer=127 rows=(\d+) misses=\d+\r?$',main,re.M)==[str(len(dr))])
    require(re.findall(r'^manet-z16f: enabled=7 bins=(\d+) rejects=0\r?$',main,re.M)==[str(len(fr))])
    require(len({tuple(r[:4]) for r in dr})==len(dr) and len({tuple(r[:3]) for r in fr})==len(fr))
    for phase,kind,mode,b,calls,checked,bad,wins,fast,px,skipped,orig,opt in dr:
        require(kind<=5 and b<8 and not bad and checked+fast<=calls)
        low=(1,16,64,256,0,257,513,1025)[b]
        group(phase)['matrix' if kind==5 else 'sample']+=px+skipped+checked*low
    for phase,kind,b,calls,checked,bad,wins,fast,px,skipped,orig,opt,probes,hits,checks,miss in fr:
        require(kind<=3 and b<4 and not bad and fast+checked+skipped==calls and hits<=fast)
        low=(1,16,64,257)[b]
        group(phase)[('half','sdf','sdf','blend_variable')[kind]]+=px+(skipped+checked)*low
    return g

def legacy_blends(main):
    blend=re.findall(r'^manet-z16b: eligible=(\d+) neon=(\d+) bad=0 sent=\d+ recv=\d+ exact=\d+ reject=0 hits=(\d+)\r?$',main,re.M)
    require(len(blend)==1)
    eligible,neon,hits=map(int,blend[0])
    require(neon+hits<=eligible)
    return eligible,neon,hits

def summarize(main, version):
    p=old(main) if version=='z22' else stripe(main)
    if p['errors']:raise ValueError(p['errors'])
    g=cpu_stages(main)
    for s,a in zip(g,p['groups']):
        if version=='z22':
            s.update(new=a['gpu_first_pixels'],copy=a['copy_pixels'],reuse=a['reuse_pixels'],audit=a['audited_pixels'])
        else:
            s.update(new=a['fpx'],copy=a['cpx'],reuse=a['rpx'],audit=a['apx'])
        s['cpu_edge_px']=a.get('cpu_edge_px',0)
        s['sample']+=s['new']+s['copy']+s['reuse']+s['audit']+s['cpu_edge_px']
        s['min_operations']=sum(s[k] for k in ('sample','matrix','half','sdf','blend_variable'))
        require(s['min_operations']>0)
        s['projection_fraction_ceiling']=s['new']/s['min_operations']
    eligible,neon,hits=legacy_blends(main)
    total=sum(q['min_operations'] for q in g)+256*eligible
    first=sum(q['new'] for q in g)
    return dict(groups=g,blend_256_operations=256*eligible,legacy_reused_256_pixels=256*hits,
                total_min_operations=total,first_projection_pixels=first,
                projection_fraction_ceiling=first/total,
                note='Only the new projection path is in the numerator. Denominator counts observed stage outputs, not frame rate, GPU utilization or time. Reuse and audit are excluded from first-use.')
def report(version):
    if not re.fullmatch('z22[a-z]?',version):raise ValueError(version)
    path,=DIST.glob(f'xnu-var53c37{version}-auto-startup-ram2c-container-t351*.log')
    raw=path.read_bytes()
    result=summarize(primary(live_transcript(raw.decode('utf8','replace'))[0]),version)
    result['raw_sha256']=sha256(raw).hexdigest()
    return result

if __name__=='__main__':
    for version in sys.argv[1:]:
        result=report(version)
        file=DIST/f'desktop-{version}-coverage.json'
        file.write_text(json.dumps(result,indent=2),encoding='utf8')
        print(version,result['first_projection_pixels'],result['total_min_operations'],result['projection_fraction_ceiling'])
        print('down',result['groups'][1])
