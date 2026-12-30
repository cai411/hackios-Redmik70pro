import unittest
from test_manet_var53c20_log import sample
from manet_var53c26_log import check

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
            tag='1/2' if b<2 else '3/2' if b<8 else '3/4'
            rows.append(f'manet-gpu: c26 tags={b} src={tag} dst={tag}')
            if not b:
                rows.append('manet-gpu: c26 cold capture=100/400 start=200 ready=300 kick=500 retired=1000 checked=6000')
            if b in (2,8):
                j=int(b==8)
                rows.insert(-3,f'manet-frame: shown={3+j} layers=1 graphics=1 base=4 at={400+j}')
                rows.append(f'manet-gpu: c24 live={b} slot={j} shown={3+j} sid=4 phase={b} delta=1')
                rows.append(f'manet-gpu: c24 ns={b} present=1000 queue=500 retire=32000 checked=38000')
                rows.append(f'manet-gpu: c26 batch={b} fifo={j} retired={j+1}')
        last+=['manet-gpu: c24 consumed=2 drops=0 closing=5',
               'manet-gpu: c23 slot=0 shown=1 sid=4 stride=3328 capture=100',
               'manet-gpu: c23 slot=1 shown=2 sid=6 stride=3328 capture=200',
               'manet-gpu: c25 pairs=9 jobs=18 raw=39744 transformed=92736 changed=0']
        for fence,lines in [(5,first),(7,last)]:
            i=s.rindex(f'manet-gpu: c1 fence={fence} ')
            s=s[:i]+'\n'.join(lines)+'\n'+s[i:]
        s=s.replace('manet-gpu: c20 returned=', 'manet-gpu: c26 stop reset=1 drain=1 removed=1 held=1 pool=17\nmanet-gpu: c20 returned=')
        r=check(s)
        self.assertTrue(r['verified'])
        self.assertTrue(r['dynamic'])
        self.assertTrue(r['cold_ms']['ready_before_second'])
        self.assertEqual(r['frame_ids'],[1,2,3,4])
        for old,new in [('fifo=1','fifo=0'),('dst=3/4','dst=3/2'),('src=3/2','src=1/2'),
                        ('retired=2','retired=1'),('drain=1 removed=1 held','drain=0 removed=1 held'),
                        ('pool=17','pool=16'),('0x2311','0x230f'),('guards=0','guards=1'),('ready=300','ready=1')]:
            self.assertIn(old,s)
            self.assertFalse(check(s.replace(old,new))['verified'],old)

        for b in range(1,9):
            tag='1/2' if b<2 else '3/2' if b<8 else '3/4'
            key=f'manet-gpu: c26 tags={b} src={tag} dst={tag}'
            f=2 if b==1 else 3 if b<8 else 4
            s=s.replace(key,key+f'\nmanet-gpu: c26 pattern={b} frame={f} target={int(b<=2)} actual={f*16+b}')
        self.assertTrue(check(s,pattern=True)['verified'])
        self.assertFalse(check(s.replace('actual=72','actual=55'),pattern=True)['verified'])
        self.assertFalse(check(s.replace('pattern=6','pattern=4'),pattern=True)['verified'])

        first='manet-frame: shown=1 layers=1 graphics=1 base=4 at=200\n'
        s=s.replace(first,'manet-gpu: c27 trigger=1 first=0\n')
        s=s.replace('pair_before=0\n','pair_before=0\n'+first).replace('start=200 ready=300','start=20 ready=50')
        s=s.replace('manet-gpu: c24 consumed','manet-gpu: c27 skipped=0 overwritten=0\nmanet-gpu: c24 consumed')
        s=s.replace('manet-frame: shown=3','manet-c27: draw=3 sid=4 rows=0xff\nmanet-frame: shown=3')
        result=check(s,pattern=True,latest=True)
        self.assertTrue(result['verified'])
        self.assertEqual(result['draws'],[dict(frame=3,sid=4,rows=8)])
        for old,new in [('draw=3','draw=4'),('rows=0xff','rows=0x100'),('trigger=1 first=0','trigger=0 first=0')]:
            self.assertFalse(check(s.replace(old,new),pattern=True,latest=True)['verified'])
