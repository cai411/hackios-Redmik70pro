"""Run the packed NEON path from the z21 linked Mach-O, with aliasing and guards."""
import random,runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'out/z16c-emulator'))
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import (UC_ARM64_REG_X0,UC_ARM64_REG_X30,UC_ARM64_REG_SP,
                                UC_CPU_ARM64_MAX,UC_ARM64_REG_PC)
tools=Path(__file__).resolve().parent
stage=tools.parent/'out'/({(): 'z21',('--z21a',): 'z21a',('--z21b',): 'z21b'}[tuple(sys.argv[1:])]+'-parts')
image=runpy.run_path(str(tools/'manet-z16e-pixel-test.py'))['image']
obj,sym,sec=image(stage/'display.o')
data,_,sections=image(stage/'libhakios26.dylib')
off=sym['_ca21_over']-sec['__text'][0]
entry=sections['__text'][0]+off
p=sec['__text'][2]+off
assert obj[p:p+8]==data[entry:entry+8] and __debug__
em=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
em.ctl_set_cpu_model(UC_CPU_ARM64_MAX)
code,done,top,bottom,out,stack=0x1000000,0x1200000,0x3000000,0x3300000,0x3500000,0x3800000
em.mem_map(code,(len(data)+4095)&~4095)
em.mem_write(code,data)
em.mem_map(stack-65536,65536)
for a in (top,bottom,out):em.mem_map(a,0x3000)
rng=random.Random(530021)
checks=0
pad=b'\xd5'*0x3000
for n in [*range(1,34),47,63,64,65,111,124,127,128,129,173,200,253,255,256,257,413,828,1023,2048]:
    for mode in range(5):
        t=bytearray(rng.randbytes(4*n))
        b=rng.randbytes(4*n)
        if mode==0:t[:]=b'\0'*(4*n)
        if mode==1:t[3::4]=b'\xff'*n
        if mode==2:t[3::4]=b'\0'*n
        if mode==3:
            for i in range(4*n):t[i]=min(t[i],t[i|3])
        t=bytes(t)
        want=bytes(min(255,v+(b[i]*(255-t[i|3])+127)//255) for i,v in enumerate(t))
        for dst in (top,bottom,out):
            start=0x3000-n*4 if mode%2 else 0x401
            for a in (top,bottom,out):em.mem_write(a,pad)
            em.mem_write(top+start,t);em.mem_write(bottom+start,b)
            for j,x in enumerate([top+start,bottom+start,dst+start,n]):
                em.reg_write(UC_ARM64_REG_X0+j,x)
            em.reg_write(UC_ARM64_REG_X30,done)
            em.reg_write(UC_ARM64_REG_SP,stack)
            em.emu_start(code+entry,done,count=300000)
            assert em.reg_read(UC_ARM64_REG_PC)==done and em.reg_read(UC_ARM64_REG_SP)==stack
            for addr,initial in [(top,t),(bottom,b),(out,pad[:n*4])]:
                expected=want if addr==dst else initial
                assert em.mem_read(addr,len(pad))==pad[:start]+expected+pad[start+n*4:],(n,mode,dst)
            checks+=1
print('PASS',checks,'linked NEON results including guards and in-place top/bottom')
