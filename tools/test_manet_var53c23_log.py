import unittest
from test_manet_var53c20_log import sample
from manet_var53c23_log import check

class Batches(unittest.TestCase):
    def test_reuse(self):
        s=sample().replace('at=200\n','at=200\nmanet-frame: shown=2 layers=1 graphics=1 base=6 at=300\n')
        lines=[]
        for j,(n,p,q,t) in enumerate([(16,213,266,'0x2301/0x2302'),(8,295,324,'0x2303/0x2304'),(8,353,382,'0x2305/0x5')]):
            lines.append(f'manet-gpu: c23 batch={j} rows={n} mid={p} end={q} marks={t} pending=1 errors=0 kept=0 pad=0 guards=0\n')
            lines.append(f'manet-gpu: c23 ns={j} stage=30000 post=100 retired=500 verify=5000\n')
        lines+=['manet-gpu: c23 slot=0 shown=1 sid=4 stride=3328 capture=5555\n',
                'manet-gpu: c23 slot=1 shown=2 sid=6 stride=3328 capture=4444\n',
                'manet-gpu: c23 pairs=3 jobs=6 raw=26496 transformed=26496 changed=0\n']
        for n,items in [(7,lines[4:]),(5,lines[:4])]:
            k=s.rindex(f'manet-gpu: c1 fence={n} ')
            s=s[:k]+''.join(items)+s[k:]
        self.assertTrue(check(s)['verified'])
        for token in ('sid=6','0x2303','0x2305','kept=0','guards=0','retired=500','mid=353','end=266','errors=0','transformed=26496'):
            self.assertFalse(check(s.replace(token,'bad',1))['verified'],token)
        self.assertFalse(check(s.replace('post=100','post=600'))['verified'])
        self.assertFalse(check(s.replace(lines[2],lines[2]*2))['verified'])
        from manet_var53c24_log import check as stream
        extra=('manet-gpu: c24 live=1 slot=0 shown=3 sid=4 phase=1 delta=11\n'
               'manet-gpu: c24 ns=1 present=1000 queue=500 retire=32000 checked=38000\n')
        r=s.replace(lines[2],'manet-frame: shown=3 layers=1 graphics=1 base=4 at=400\n'+lines[2])
        r=r.replace(lines[3],lines[3]+extra).replace(lines[6],'manet-gpu: c24 consumed=1 drops=0 closing=0\n'+lines[6])
        r=r.replace('c23 pairs=3 jobs=6 raw=26496 transformed=26496','c24 pairs=3 jobs=6 raw=33120 transformed=19872').replace('detached=1 shown=2','detached=1 shown=3')
        self.assertTrue(stream(r)['verified'])
        from manet_var53c24a_log import check as prewarmed
        f='manet-frame: shown=1 layers=1 graphics=1 base=4 at=200\nmanet-frame: shown=2 layers=1 graphics=1 base=6 at=300\n'
        warm=r.replace(f,'').replace('worker=1 shown=1','worker=1 shown=0')
        warm=warm.replace(lines[0],'manet-gpu: c24a ready=1 pair_before=0\n'+f+'manet-gpu: c24a pair=1 fallback=0\n'+lines[0])
        self.assertTrue(prewarmed(warm)['verified'])
        self.assertFalse(prewarmed(warm.replace('phase=1','phase=0'))['verified'])
        self.assertFalse(prewarmed(warm.replace('fallback=0','fallback=1'))['verified'])
        for k in ('live=1','base=4 at=400','retire=32000','raw=33120','consumed=1'):
            self.assertFalse(stream(r.replace(k,'bad'))['verified'])
