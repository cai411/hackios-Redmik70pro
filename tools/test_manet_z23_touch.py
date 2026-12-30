import unittest
from manet_z23_touch import analyze

EVENTS = '\n'.join(f'manet-z16d: hid p={p} posted={p*100} read={p*100+1} start={p*100+2} end={p*100+3}' for p in range(2,10))
PAIR = ('manet-z23w: link start=197 down=210 tick=220 first=200 last=250 end=340 n=4 peak=20 range=1\n'
        'manet-z23w: requests warm=1 drag=0 down=1 move=3 up=1')
ROWS = [dict(phase=2, frame=i, begin=a, end=b, fence=f) for i,(a,b,f) in enumerate(
        [(191,204,1), (204,206,0), (207,212,2), (225,235,3), (280,300,4)])]


class Touch(unittest.TestCase):
    def run_case(self, pair=PAIR, rows=ROWS):
        return analyze(EVENTS+'\n'+pair, {'timing': {'rows':rows}})['phases'][2]

    def test_first_new_write(self):
        p = self.run_case()
        self.assertEqual((p['hid_us'],p['notify_us'],p['tick_us']),(3,7,10))
        self.assertEqual((p['first_frame'],p['first_us'],p['after_tick_us']),(2,12,35))
        self.assertNotIn('first_us',self.run_case(rows=ROWS[-1:]))

    def test_unknown(self):
        for pair in ('', PAIR+'\n'+PAIR, PAIR.replace('down=1','down=2'),
                     PAIR.replace('tick=220','tick=0'), PAIR.replace('down=210','down=202'),
                     PAIR.replace('end=340','end=240')):
            self.assertNotIn('notify_us', self.run_case(pair))
        self.assertFalse(analyze(EVENTS+EVENTS,{})['phases'])
        self.assertFalse(analyze(EVENTS,{'diagnostic': {'rows':ROWS}})['timing_verified'])
