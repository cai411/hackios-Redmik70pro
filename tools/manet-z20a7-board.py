"""Reuse the bounded z20a4 worker on the z20a2 board; queue 3 uses ABI 21/6."""
from pathlib import Path
import hashlib
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
work=base/'var53c37z20a7-clean'
assert Path.cwd()==work
source=(tools/'manet-z20a4-board.py').read_text()
source=source.replace("var53c37z20a4-clean","var53c37z20a7-clean")
source=source.replace("if path.read_bytes() not in [data,text.encode()]", "if path.read_bytes() not in [data,text.encode()]")
source=source.replace("inc('paint.inc')","paint")
source=source.replace("if(hdr[1]==Z20_PAINT)return paint20(a);","if(extended18 && (hdr[1]==21 || hdr[1]==6))return method27(hdr[1],a);")
marker="    ('    IOReturn import20(',"
assert source.count(marker)==1
source=source.replace(marker,"""    ('    uint64_t z12Retired;',inc27+'    uint64_t z12Retired;'),
    ('z12Used=false;z12Retired=0;', 'z12Used=false;z12Retired=0;retired27=0;'),
    ('words[3]=extended18?1:0;', 'words[3]=extended18?0x40000049u:0;'),
    ('if(extended18 && (hdr[1]==6 || hdr[1]==21 || hdr[1]==0x5a160001u))','if(extended18 && hdr[1]==0x5a160001u)'),
"""+marker)
inc27=(tools/'manet-z20a7-methods.inc').read_text()+'\n'
raw=(tools/'manet-z20a4-paint.inc').read_text()
paint='    IOReturn paint27(IOExternalMethodArguments *args,const z20_request &request,uint64_t dst) {\n'+raw[raw.index('        for(unsigned i=0;'):]
paint=paint.replace('if(!s->memory','if(b.handle!=dst || !s->memory')
paint=paint.replace('memcpy(args->structureOutput','retired27=fence;\n            memcpy(args->structureOutput')
exec(compile(source,'manet-z20a4-board.py','exec'))
assert 'method27(hdr[1],a)' in (work/'hk/drivers/iokit/MiniIOMobileFramebuffer.cpp').read_text()
