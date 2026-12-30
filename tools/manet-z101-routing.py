"""Split pre-submit causes and avoid staging trivial source-over spans."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z100-routing.py'))['attach'](parts)
    parts['manet-z100-layer.inc']=(t/'manet-z101-layer.inc').read_bytes()
    for name,a,b in [
        ('76-live',b'c89_dump();c90_dump();',b'c89_dump();c90_dump();c101_dump();'),
        ('16f-render',b'ZB_SET(c100_abort,1);',b'c101_fail(R101_DISABLED);')]:
        key='manet-z'+name+'.inc'
        if parts[key].count(a)!=1:raise ValueError(key)
        parts[key]=parts[key].replace(a,b)
    return parts
