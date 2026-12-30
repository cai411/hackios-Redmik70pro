"""Replace only CA22 sampling, keeping z81 input handling and submission limits."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z81-routing.py'))['attach'](parts)
    key='manet-z41-plane.inc'
    old='manet-z79-sample.inc'
    new='manet-z82-sample.inc'
    assert parts[key].count(old.encode())==1
    parts[key]=parts[key].replace(old.encode(),new.encode())
    del parts[old]
    parts[new]=(t/new).read_bytes()
    return parts
