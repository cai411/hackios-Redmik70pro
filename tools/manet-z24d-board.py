"""Isolated diagnostic copy of the measured z23 board sources."""
from pathlib import Path
from hashlib import sha256
base=Path.home()/'manet-build'
prime=Path.cwd()==base/'var53c37z24p-clean'
if not prime and Path.cwd()!=base/'var53c37z24d-clean':
    raise RuntimeError('wrong diagnostic worktree')
board=Path('hk/drivers/board')
for name,digest in {
    'input.c':'f1b31776496898537f685679fa2c607fa045fa5e4b7c4a3424848a5a51a2046d',
    'manet-var53c23-batches.h':'f810bea66f87db34d95e97451e96d9334b94b7fc22b753cd94bd769904a93b27',
    'manet-var53c20-worker.h':'f93fa5fe2428cd9ec9c06e8298e73da7de509dc9f24d9aa2274706447200a8c9',
    'manet_a750.h':'9dd3e3b0dceb350513b44209fa39e8d8ad8026dd5ef74f8689154de4486146f2',
    'manet_a750_map.h':'0a1aad782ecf493b780f51118952d02949bf1f914b8135e69219389302cc7f51'
}.items():
    p=board/name
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=digest:raise ValueError(name)
    if name.startswith('manet_a750'):
        if raw.count(b'seconds != 345')!=1:raise ValueError(name)
        out=raw.replace(b'seconds != 345',b'(seconds != 295 && seconds != 200)')
        p.write_bytes(out)
        print(name,sha256(out).hexdigest())
if prime:
    p=board/'goodix.c'
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!='8d34169149f8e11fee9de7c20c69aaf32ffb22cde2cce7e255e9f3aa69d5b4ab':
        raise ValueError('unexpected Goodix input')
    if raw.count(b'!arm37 && ms>=245000 && reader')!=1:raise ValueError('arm condition')
    raw=raw.replace(b'!arm37 && ms>=245000 && reader',b'!arm37 && ms>=241500 && reader')
    p.write_bytes(raw)
    print(p,sha256(raw).hexdigest())
