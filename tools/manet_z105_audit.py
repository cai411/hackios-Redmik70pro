"""Reconcile z105 admission with actual per-slot and per-direction results."""
from pathlib import Path
import json
from manet_z23_layers import record
from manet_z97_pacing import regions,audits
from manet_z20e_compare import primary, live_transcript, separate_d31


def audit(lines,data,slots):
    tex=record(lines,'manet-z105: ','held probes deferred compact pair age')
    cc=record(lines,'manet-z105c: ','tried done us')
    spill=record(lines,'manet-z105m: ','extra94 hits94 extra95 hits95')
    ctl=data['control79']
    if (not 0<=cc['done']<=cc['tried']<=1 or cc['us']>ctl['elapsed'] or
        (not cc['tried'] and cc['us']) or
        (cc['tried'] and (ctl['loaded']!=3 or ctl['views']!=3 or not ctl['outside_drag']))):
        raise ValueError('unverified idle properties')
    for axis in ('94','95'):
        matrix=data['focus'+axis]['matrix']
        if (spill['hits'+axis]>min(spill['extra'+axis],matrix['hits']) or
            spill['extra'+axis]>matrix['trials'] or matrix['bad']):
            raise ValueError('matrix cache counts '+axis)
    s=data['focus95']['slots']
    held=tex['held']
    dual=slots['strips']
    if (held>1 or tex['pair']!=dual['paired'] or
        tex['compact']+tex['pair']!=int(held and len(s)==2) or
        (not held and any(tex.values())) or
        (held and (not s or s[0]['n']<512 or s[0]['h']<1024 or
                   (dual['end0']-dual['first0'])*2>=s[0]['h']))):
        raise ValueError('inconsistent first band')
    if (tex['pair'] and tex['age']<200000) or (not (tex['pair'] or tex['compact']) and tex['age']):
        raise ValueError('second band deadline')
    if tex['compact']:
        row=s[1]
        if (not tex['probes'] or tex['age']<33334 or row['kind']!=2 or
            not 96<=row['n']==row['w']<=256 or not 16<=row['h']<=256 or
            row['x']!=32768 or row['dx']!=65536 or dual['first1']!=0):
            raise ValueError('compact geometry')
    return dict(admission=tex,properties=cc,overflow=spill)


def analyze(root,version,data):
    raw=root/'dist'/f'xnu-var53c37{version}-auto-startup-ram2c-container-t236.log'
    lines=separate_d31(primary(live_transcript(raw.read_text(encoding='utf8',errors='replace'))[0])).splitlines()
    slots=regions(lines,data)
    slots['audits']=audits(lines,data,slots)
    result=audit(lines,data,slots)
    result['slots']=slots
    return result


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    d=json.loads((root/'dist/z105-comparison.json').read_text(encoding='utf8'))['z105']
    result=analyze(root,'z105',d)
    text=json.dumps(result,indent=2)
    print(text)
    (root/'z105-audit.json').write_text(text+'\n',encoding='utf8')
