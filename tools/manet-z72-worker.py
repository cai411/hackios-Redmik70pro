"""Print the retired desktop counters ahead of the optional z11 copy wait."""
from pathlib import Path
from hashlib import sha256
base=Path.home()/'manet-build'
root=base/'var53c37z72-clean'
if Path.cwd()!=root:raise ValueError('expected isolated z72 tree')
prior=base/'var53c37z71-clean'
board=Path('hk/drivers/board/manet-var53c20-worker.h')
driver=Path('hk/drivers/iokit/MiniIOMobileFramebuffer.cpp')
if sha256(driver.read_bytes()).hexdigest()!='e67048a4a24849f3808b11b909be5006faad451319d7859620849246fcdb098b':
    raise ValueError('expected z71 allocator')
src=(prior/board).read_text()
wait='    if(ok)z11_worker();\n'
a=src.index(wait)
b=src.index('    if(ok)z18_worker();',a)
body=src[a+len(wait):b]
if body.strip()!=r"""hakios_say("manet-z25: desktop prefix before z18\n");
    extern void manet_d32_dump(void);
    manet_d32_dump();
    extern void manet_ca22_dump(void);
    manet_ca22_dump();""":raise ValueError(body)
if not src.index('manet-gpu: c20 complete=')<a:raise ValueError('wrong order')
result=src[:a]+body.replace('manet-z25: desktop prefix before z18','manet-z72: desktop prefix before z11')+wait+src[b:]
if board.read_text() not in (src,result):raise ValueError('unexpected worker source')
assert result.count('    manet_d32_dump();')==1 and result.index('    manet_d32_dump();')<result.index(wait)
board.write_text(result)
print('z72 worker',sha256(board.read_bytes()).hexdigest())
