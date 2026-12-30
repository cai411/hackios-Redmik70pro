"""Verify the six additional graphics entries against local 24B119, offline."""
from pathlib import Path
import runpy,struct,hashlib,capstone
tools=Path(__file__).parent
user=runpy.run_path(str(tools/'manet-z108-user.py'))
e=runpy.run_path(str(tools/'manet-z16e-pixel-test.py'))
read=e['renderer_bytes']()
stage=user['stage']
data,fn,parts=e['image'](stage/'libhakios26.dylib')
_,symbols,sections=e['image'](stage/'display.o')
delta=parts['__text'][0]-sections['__text'][0]
table=data.index(struct.pack('<III',0x459bad4,0x31c,0xce3160dc))
cs=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
cs.detail=True
for k,(offset,n,h,pin,prefix) in enumerate(user['rows'],10):
    row=read(0x180000000+offset,n)
    assert hashlib.sha256(row).hexdigest()==pin
    v=2166136261
    for b in row:v=((v^b)*16777619)&0xffffffff
    assert v==h and struct.unpack_from('<III',data,table+k*12)==(offset,n,h)
    pos=delta+symbols['_zc_ref'+str(k)]
    assert data[pos:pos+16]==row[:16]==bytes.fromhex(prefix)
    ops=list(cs.disasm(data[pos+16:pos+32],pos+16))
    assert [op.mnemonic for op in ops]==['adrp','add','ldr','br']
    assert ops[2].operands[1].mem.disp==k*8
    addr=ops[0].operands[1].imm+ops[1].operands[2].imm
    bss,size,_=parts['__bss']
    assert bss<=addr<=bss+size-128
    print('verified 24B119',k,hex(offset),n)
