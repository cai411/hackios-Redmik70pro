"""Group time spent inside measured worker-zero wrappers, including probes."""
import re
names=('ARGB8-A','ARGB8-B','ARGB8-C','A8-A','A8-B','matrix','Sover','RGBAh','rect SDF','supercircle SDF')
def profile(text):
    rows={}
    stats={}
    for line in text.splitlines():
        if 'manet-z58: ' not in line:continue
        part=line.split('manet-z58: ')[1]
        if not re.fullmatch(r'[a-z]+=\d+(?: [a-z]+=\d+)*',part):raise ValueError('malformed timing')
        d={k:int(v) for k,v in re.findall(r'([a-z]+)=(\d+)',part)}
        if 'desktop' in d:
            target=d['desktop']
            if target not in (0,1) or target in stats or d['observed']>d['calls'] or d['body']+d['lead']+d['tail']!=d['elapsed']:
                raise ValueError('invalid worker totals')
            stats[target]=d
        else:
            key=d['target'],d['op'],d['wide']
            if key in rows or key[0]>1 or key[1]>=len(names) or key[2]>1 or not d['calls']:
                raise ValueError('invalid cost key')
            if (d['wide'] and d['pixels']<96*d['calls']) or (not d['wide'] and d['pixels']>95*d['calls']):
                raise ValueError('span lengths')
            d['name']=names[key[1]]
            rows[key]=d
    if len(stats)!=2:raise ValueError('incomplete sample')
    for target,d in stats.items():
        d['ops']=sorted([r for k,r in rows.items() if k[0]==target],key=lambda r:-r['us'])
        d['covered']=sum(r['us'] for r in d['ops'])
        d['remaining']=d['body']-d['covered']
        if d['remaining'] < -d['observed']:raise ValueError('overlapping measurements')
    return stats
