"""Correlate one queue 3 pass, real completion, and offscreen readback."""
import re
from manet_var53c37z20a5_log import check as prior, primary, live_transcript
from manet_var53c37z19_log import FB_PREFIX

def evidence(main, sid, handle):
    proof=dict(submitted=False,completed=False,waited=False,pixels_match=False,
               desktop_fps=None)
    cursor=0
    def one(label,pattern):
        nonlocal cursor
        prefix='^'
        if label=='readback':
            if main.count('manet-z27: pixels=')!=1:
                raise ValueError(label)
            prefix+=rf'(?:{FB_PREFIX})?'
        if label=='release':
            # A clipped 191-byte frame report can lose its final newline.
            # Bind the one release to this exact imported surface and handle.
            if main.count('manet-z20k: drop=')!=1:
                raise ValueError(label)
            prefix+=rf'(?:{FB_PREFIX})?'
        rows=list(re.finditer(prefix+r'manet-'+pattern+r'\r?$',main,re.M))
        if len(rows)!=1 or rows[0].start()<cursor:
            raise ValueError(label)
        cursor=rows[0].end()
        return rows[0]
    try:
        one('surface',rf'z20: surface={sid} imported=1')
        ib=one('submit',rf'z27k: method=21 queue=3 ib=([1-9]\d*) dst={handle} sid={sid} layers=3')[1]
        if int(ib)==handle:raise ValueError('aliased IB')
        proof.update(submitted=True,ib=int(ib))
        ns=one('GPU stamp',r'z20p: solids=3 ns=([1-9]\d*) stamp=8')[1]
        one('detach',r'z20p: ticket=8 fence=8 reset=1 drain=1 removed=1 branch=0 irq=0')
        one('surface completion',rf'z20k: paint={handle} sid={sid} layers=3 fence=8')
        one('submit reply',r'z27: method=21 bytes=128 rc=0 fence=8')
        proof.update(completed=True,gpu_ns=int(ns))
        one('wait',r'z27k: method=6 queue=3 fence=8 timeout=5000000000 retired=1')
        one('wait reply',r'z27: method=6 bytes=24 rc=0 fence=8')
        proof['waited']=True
        us=one('draw',rf'z27: sid={sid} layers=3 submit=0 us=(\d+)')[1]
        proof['submit_us']=int(us)
        row=one('readback',r'z27: pixels=1483776 bad=(\d+) padding=(\d+) hash=([0-9a-f]{8})')
        proof['overlap']=row[0].startswith('MiniIOMobileFramebuffer: ')
        proof.update(bad=int(row[1]),padding=int(row[2]),hash=row[3])
        if proof['bad'] or proof['padding']:raise ValueError('pixels or padding')
        release=one('release',rf'z20k: drop={handle} sid={sid}')
        proof['joined_release']=release[0].startswith('MiniIOMobileFramebuffer: ')
        proof['pixels_match']=True
    except ValueError as err:
        proof['error']=str(err)
    return proof


def check(raw):
    result=prior(raw)
    main=primary(live_transcript(raw.decode('utf8','replace'))[0])
    surface=result['surface_z20']
    proof=evidence(main,surface.get('sid'),surface.get('handle'))
    result['draw_z20a7']=proof
    result['verified_z20a7']=bool(result['returned_z19'] and result['import_verified_z20a5']
                                  and proof['pixels_match'])
    return result
