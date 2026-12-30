import unittest
from manet_z56_clock import windows

class Clock(unittest.TestCase):
    timing=dict(phases={8:dict(held=dict(start_us=950,stop_us=21000))},
                rows=[dict(phase=8,frame=4,end=20000,dt=19000,begin=13000)])
    def setUp(self):
        self.log=''
        for p in (2,4,6,8):
            self.log+=f'manet-z16d: hid p={p} posted=950 read=1000\n'
            for k,bits in enumerate((0x3,0x2,0,0x800,1)):
                self.log+=f'manet-z56: p={p} k={k} base=1000 bits='+format(bits,'0256x')[::-1]+'\n'
    def test_overlap(self):
        g=windows(self.log,self.timing)[8]['gaps'][0]
        self.assertEqual(g['trace'],dict(bins=12,any=3,draw=2,desktop=1,bind=0,finish=1,draw_start=1,longest_blank=9))
    def test_clock(self):
        for s in [self.log[:-5],self.log*2,self.log.replace('read=1000','read=999')]:
            self.assertIn('error',windows(s,self.timing))
