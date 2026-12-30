"""Read the one retained transcript. Never count snapshots as panel frames."""
from pathlib import Path
import json,re
from manet_z20e_compare import inspect,DIST,primary,live_transcript

def counters(text,key):
    lines=re.findall(re.escape(key)+r'([a-zA-Z0-9_]+=+[0-9]+(?: [a-zA-Z0-9_]+=[0-9]+)*)',text)
    if len(lines)!=1:return None
    return {k:int(v) for k,v in re.findall(r'([a-zA-Z0-9_]+)=(\d+)',lines[0])}

def review(ver):
    path=DIST/f'xnu-var53c37{ver}-auto-startup-ram2c-container-t301.log'
    data=inspect(path)
    text=primary(live_transcript(path.read_bytes().decode('utf8','replace'))[0])
    stats={}
    for prefix,key in [('manet-z31: ','query'),('manet-z31: ','sid'),('manet-c30: CA23 k ','submitted'),('manet-z30: ','rows'),('manet-z29clip: ','seen'),('manet-z28: ','fg'),('manet-z28: ','anchored'),('manet-z26: ','begin'),('manet-z26: ','blends'),('manet-z26: bucket ','samples'),
                       ('manet-ca24: ','begins'),('manet-ca23: ','sent'),('manet-ca23: ','image_calls')]:
        entries=[line for line in text.splitlines() if prefix+key+'=' in line]
        stats[key]=counters(entries[0],prefix) if len(entries)==1 else None
    data['capture']=stats
    down=data.get('timing',{}).get('phases',{}).get(8,{})
    if not down:down=data.get('timing',{}).get('phases',{}).get('8',{})
    print(ver,data['errors'],data.get('snapshot'),data.get('retired'),down)
    print(stats)
    return data

if __name__=='__main__':
    results={v:review(v) for v in ('z25','z26','z27r','z28','z29','z30','z31')}
    (DIST/'z31-comparison.json').write_text(json.dumps(results,indent=2),encoding='utf8')
