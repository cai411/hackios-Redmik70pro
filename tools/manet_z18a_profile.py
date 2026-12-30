"""Check the two compiled board inputs against the selected loader deadline."""
from pathlib import Path
from hashlib import sha256
import re

def verify(directory, seconds, options, pins):
    if seconds != 345 or options.split().count('manet_gpu=2')!=1:
        raise ValueError('unexpected A750 capture profile')
    if any(word.startswith('loader_return_after=') for word in options.split()):
        raise ValueError('duplicate return deadline')
    for name,digest in zip(('manet_a750.h','manet_a750_map.h'),pins,strict=True):
        data=(Path(directory)/name).read_bytes()
        if sha256(data).hexdigest()!=digest:
            raise ValueError('unexpected board source '+name)
        if data.count(b'"loader_return_after"')!=1 or re.findall(rb'\bseconds\s*!=\s*(\d+)',data)!=[str(seconds).encode()]:
            raise ValueError('GPU deadline mismatch '+name)
    return seconds
