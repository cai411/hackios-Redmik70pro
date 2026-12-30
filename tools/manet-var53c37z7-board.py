from pathlib import Path
import sys,re
board=Path(sys.argv[1])
fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
tools=Path(__file__).resolve().parent
if fb.read_bytes()!=(Path.home()/'manet-build/var53c37z5a-clean/hk/drivers/iokit'/fb.name).read_bytes():
    raise ValueError('z5a framebuffer changed')
dt=(tools.parent/'dump/manet.dts').read_text()
chips=re.findall(r'qcom,chipid = <(0x[0-9a-f]+)>;',dt)
if chips!=['0x43051401'] or 'qcom,ubwc-mode = <0x4>;' not in dt: raise ValueError(chips)
regs=(board/'manet-c-regs.h').read_text()
for k,v in [('GMEM_RANGE_MIN_LO','0x1000000'),('GMEM_RANGE_MAX_LO','0x12fffff'),('TRAP_BASE_LO','0xfffff000'),('TRAP_BASE_HI','0x1ffff')]:
    if 'GEN7_UCHE_'+k+','+v+'}' not in regs: raise ValueError(k)
src=fb.read_text()
anchor='static void\npublishAccelerator(IOService * provider)'
call='publishAccelerator(provider);'
if src.count(anchor)!=1 or src.count(call)!=1: raise ValueError('publish site')
code=(tools/'manet-var53c37z7-info.inc').read_text().replace('MANET_DT_CHIP',chips[0]+'u')
fb.write_text(src.replace(anchor,code+'\n'+anchor).replace(call,call+'\n\t\tpublishManetInfo(provider);'))
