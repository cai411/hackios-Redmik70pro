import unittest
from test_manet_var53c20_log import sample
from manet_var53c25_log import check

class Loop(unittest.TestCase):
    def test_loop(self):
        s=sample().replace('worker=1 shown=1','worker=1 shown=0').replace('detached=1 shown=2','detached=1 shown=4').replace('latest=3','latest=4')
        first=['manet-gpu: c24a ready=1 pair_before=0','manet-frame: shown=2 layers=1 graphics=1 base=6 at=300','manet-gpu: c24a pair=1 fallback=0']
        last=[]
        for b in range(9):
            rows=last if b==8 else first
            end=206+22*b
            marks=f'{0x2301+2*b:#x}/{5 if b==8 else 0x2302+2*b:#x}'
            rows.append(f'manet-gpu: c23 batch={b} rows={8 if b else 16} mid={end-11 if b else 189} end={end} marks={marks} pending=1 errors=0 kept=0 pad=0 guards=0')
            rows.append(f'manet-gpu: c23 ns={b} stage=30000 post=100 retired=500 verify=5000')
            if b in (2,8):
                j=int(b==8)
                rows.insert(-2,f'manet-frame: shown={3+j} layers=1 graphics=1 base=4 at={400+j}')
                rows.append(f'manet-gpu: c24 live={b} slot={j} shown={3+j} sid=4 phase={b} delta=1')
                rows.append(f'manet-gpu: c24 ns={b} present=1000 queue=500 retire=32000 checked=38000')
        last+=['manet-gpu: c24 consumed=2 drops=0 closing=5',
               'manet-gpu: c23 slot=0 shown=1 sid=4 stride=3328 capture=100',
               'manet-gpu: c23 slot=1 shown=2 sid=6 stride=3328 capture=200',
               'manet-gpu: c25 pairs=9 jobs=18 raw=39744 transformed=92736 changed=0']
        for fence,lines in [(5,first),(7,last)]:
            i=s.rindex(f'manet-gpu: c1 fence={fence} ')
            s=s[:i]+'\n'.join(lines)+'\n'+s[i:]
        self.assertTrue(check(s)['verified'])
        # The first boot layer must never count as one of the late pair.
        second='manet-frame: shown=2 layers=1 graphics=1 base=6 at=300\n'
        trigger='manet-gpu: c20 worker=1 shown=0'
        marker='manet-gpu: c25b window=1 wait_pair=1\n'
        late=s.replace(second,'').replace(trigger,second+trigger[:-1]+'1')
        late=late.replace('pair_before=0','pair_before=1')
        late=late.replace('manet-frame: shown=1','manet-frame: shown=9 layers=1 graphics=1 base=5 at=100\n'+marker+'manet-frame: shown=1')
        self.assertTrue(check(late)['verified'])
        import re
        moved=re.sub(r'\b(shown=|pair=|pair_before=|latest=)([1-4])\b',lambda m:m[1]+str(int(m[2])+5),late)
        self.assertTrue(check(moved)['verified'])
        self.assertFalse(check(moved.replace('pair_before=6','pair_before=1'))['verified'])
        self.assertFalse(check(late.replace(marker,''))['verified'])
        self.assertFalse(check(late.replace(marker,marker*2))['verified'])
        for token in ('live=8 slot=1','0x2311','retire=32000','fallback=0','consumed=2','guards=0','jobs=18','raw=39744','mid=189'):
            self.assertFalse(check(s.replace(token,'bad'))['verified'],token)
