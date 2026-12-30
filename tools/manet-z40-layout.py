"""Inspect argument use in local QuartzCore software rasterizer functions."""
from manet_sigbus import DEFAULT_DIR,CACHE,Cache
from capstone import Cs,CS_ARCH_ARM64,CS_MODE_ARM
from hashlib import sha256
import sys
c=Cache(DEFAULT_DIR)
assert c.symbol_uuid.hex()=='b871570af7753d3cba3b356642c77d42'
def get(addr,n):
    part,pos=c.locate(addr)
    with (DEFAULT_DIR/(CACHE+part)).open('rb') as f:
        f.seek(pos)
        return f.read(n)
cs=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        a,n=arg.split(':')
        start=0x180000000+int(a,16)
        buf=get(start,int(n,16))
        print(a,sha256(buf).hexdigest())
        for ins in cs.disasm(buf,start):
            print(f'{ins.address-0x180000000:x} {ins.mnemonic} {ins.op_str}')
