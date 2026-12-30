"""Require actual native output, an exact coordinate model, and a retired GPU row."""
import json
import re
import sys
from pathlib import Path
from manet_var53c37x_log import check as stream_check

def scanline(s):
    # A record can appear in both console and recovered kernel buffers.
    def fields(name,keys):
        groups=set(re.findall('manet-z2: '+name+' '+' '.join(
            k+'=([0-9a-fA-F]+)' if k in ('first','last') else k+'=(-?[0-9]+)' for k in keys.split()),s))
        if len(groups)!=1:return {}
        return {k:int(v,16 if k in ('first','last') else 10) for k,v in zip(keys.split(),groups.pop())}
    native=fields('native','seq mode min max frac model_diff first last')
    stage=fields('stage','rc err bytes')
    done=fields('done','calls mode nonflat reject state')
    source=fields('input','model_diff frac min max')
    job=fields('row','pixels batches diff bad max guard unwritten elapsed_ns')
    layout=fields('source','w h stride packed x0 y0 x1 y1')
    selection=fields('filter','full flat invalid')
    contrast=fields('range','span levels')
    expanded='manet-z2: filter' in s or 'manet-z2: source' in s
    layout_ok=not expanded or bool(layout and selection and
        0<layout['w']<=layout['stride']<=8192 and layout['w']<=4096 and 0<layout['h']<=4096 and
        layout['packed']==int(layout['w']>230 or layout['h']>176) and
        all(0<=layout[k+str(i)]<=(layout[d]-1)*256 for i in (0,1) for k,d in [('x','w'),('y','h')]))
    range_ok='manet-z2: range' not in s or bool(contrast and native and
        contrast['span']==native['max']-native['min'] and 2<=contrast['levels']<=contrast['span']+1)
    verified=bool(native and stage and done and source and job and layout_ok and range_ok and
        0<native['seq']<=min(done['calls'],262144 if expanded else 4096) and done['state']==3 and done['nonflat']>0 and
        stage==dict(rc=0,err=0,bytes=230*176+2*256*4) and
        0<=native['min']<native['max']<=255 and 0<=native['frac']<=256 and
        all(native[k]==v for k,v in source.items()) and not source['model_diff'] and
        job['pixels']==256 and job['batches']==4 and job['elapsed_ns']>0 and
        0<=job['diff']<=256 and 0<=job['max']<=2 and bool(job['diff'])==bool(job['max']) and
        job['bad']==job['guard']==job['unwritten']==0 and
        not re.search(r'manet-z2: (failed|skip|mismatch)',s))
    return dict(native=native,stage=stage,done=done,source=source,job=job,verified=verified,
                layout=layout,selection=selection,contrast=contrast,
                interpolated_multilevel=verified and native['frac']>0 and bool(contrast)
                    and contrast['span']>=16 and contrast['levels']>=4)

def check(s):
    r=stream_check(s)
    r['scanline']=scanline(s)
    r['verified_z2']=r['verified_w'] and r['scanline']['verified']
    return r

if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
