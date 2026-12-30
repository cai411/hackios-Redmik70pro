from pathlib import Path
tools=Path(__file__).resolve().parent
assert Path.cwd()==Path.home()/'manet-build/var53c37z45-clean'
src=(tools/'manet-z31-board.py').read_text().replace('var53c37z31-clean','var53c37z45-clean').replace('manet-z31-surface.inc','manet-z39-surface.inc')
exec(compile(src,'z39-generated.py','exec'))

from hashlib import sha256
board=Path('hk/drivers/board')
p=board/'goodix.c'
s=p.read_bytes()
assert sha256(s).hexdigest()=='514d9b55ff8ae8ac2a5a131849b62e21aa48d1ddc1335dd6f51ad598dafedcc0'
for old,new,n in [(b'239500',b'194500',1),(b'241500',b'196500',1),(b'244000',b'199000',2)]:
    assert s.count(old)==n
    s=s.replace(old,new)
p.write_bytes(s)
for name in ('manet_a750.h','manet_a750_map.h'):
    p=board/name
    s=p.read_bytes()
    assert s==(tools.parent/'dist/xnu27-var53c37z39'/name).read_bytes()
    assert s.count(b'seconds != 295')==1
    p.write_bytes(s.replace(b'seconds != 295',b'seconds != 230'))
