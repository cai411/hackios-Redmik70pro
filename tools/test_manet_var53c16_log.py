import unittest
from test_manet_var53c15a_log import sample
from manet_var53c16_log import HEADER,END,check,warm_frames,frames

def record():
    part=[v[11:] for v in sample().splitlines() if v.startswith('manet-gpu: ')]
    part.remove(HEADER)
    part.remove(END)
    part.insert(-7,'b5f reset=1 hfi=1 ack=1 value=0x1 status=0x1')
    rows=[HEADER]
    for n,echo in ((1,'10030c'),(2,'80030c')):
        rows+=[f'c16 pass={n} release=1','b5f cm3_reset=0 init=0x100 ready=1 hfi_before=0x1',
            f'c16 query=1 echo=0x{echo} value=0x1',
            'b5u start=1 alloc=0 next=0x60040000 cmd=224/224 msg=20/20 gx_off=1',
            f'c1 dma=1 value=0xa750000{n}']
        if n==2:
            table=dict(zip(frames(),warm_frames()))
            for j,v in enumerate(part):
                if ' hash=' in v:
                    h=v.split(' hash=')[1].split()[0]
                    part[j]=v.replace(h,hex(table[int(h,0)]))
        rows+=part
        if n==1:
            rows+=['c15a begin=2 status=0x1010006 busy=0x1 ack=0x1',
                'c15a end=2 hit=1 reply=0x3 req=0 status=0x1000000 busy=0 valid=1',
                'c16 wake=1 retained=0 init=0x100 hfi=0x1/0x1',
                'c16 staged=1 init=0 hfi=0/0x1 ctrl=0x1 gfx=0x3']
    return ''.join('manet-gpu: '+v+'\n' for v in rows+[END])

class Restart(unittest.TestCase):
    def test_restart(self):
        s=record()
        self.assertTrue(check(s+s)['restart'])
        self.assertFalse(check(sample()*2)['restart'])
    def test_retained(self):
        s=record()
        for n,base in enumerate(('0','0x61000000')):
            dma=f'manet-gpu: c1 dma=1 value=0xa750000{n+1}'
            regs=f'manet-gpu: c16a warm={n} sqe={base},0 r=0 w=0 ctl=0x1 fault=0 intr=0'
            s=s.replace(dma,regs+'\n'+dma)
        self.assertTrue(check(s)['restart'])
        for key in ('0x61000000',' r=0',' w=0',' intr=0'):
            self.assertFalse(check(s.replace(key,key+'1'))['restart'])
    def test_stale(self):
        s=record()
        for token in ('0x80030c','0xa7500002','staged=1','pass=2','reply=0x3','ready=1 hfi','removed=0',hex(next(warm_frames()))):
            self.assertIn(token,s)
            self.assertFalse(check(s.replace(token,token+'9'))['restart'],token)
