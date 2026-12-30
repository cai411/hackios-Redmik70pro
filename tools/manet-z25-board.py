"""Report the committed desktop prefix before independent Metal work."""
from pathlib import Path
if Path.cwd()!=Path.home()/'manet-build/var53c37z25-clean':
    raise RuntimeError('unexpected tree')
p=Path(__file__).with_name('manet-z24d-board.py')
exec(compile(p.read_text().replace('z24p-clean','z25-clean'),str(p),'exec'))
worker=board/'manet-var53c20-worker.h'
s=worker.read_text()
i=s.index('    extern void manet_d32_dump(void);')
j=s.index('    manet_d32_dump();',i)+len('    manet_d32_dump();')
old='    if(ok){z11_worker();z18_worker();}'
assert s.count(old)==1 and s.count('manet_d32_dump();')==1
worker.write_text((s[:i]+s[j:]).replace(old,'''    if(ok)z11_worker();
    hakios_say("manet-z25: desktop prefix before z18\\n");
'''+s[i:j]+'''
    if(ok)z18_worker();'''))
