import unittest
from manet_var53c14a_log import check,expected,frames

def fixture():
    import re
    text=''.join('manet-gpu: '+p.replace(r'\d+','1').replace('(?:0|0x400)','0x400').replace(r'\w+','0x1')+'\n' for p in expected())

    return re.sub(r'async=(\d+) slot=(\d) draw=1 retired=(\d+) seen=1 ready=\[01\]',lambda m:f'async={m[1]} slot={m[2]} draw={m[3]} retired={m[3]} seen={int(m[1])-2} ready=0',text)
class Surface(unittest.TestCase):
    def test_complete(self):
        r=check(fixture())
        self.assertTrue(r['validated'])
        self.assertEqual((r['frames'],r['fences'],r['halt'],r['off']),(32,69,False,False))
        self.assertEqual(len(set(frames())),32)
    def test_bad(self):
        for key in ('cmd=5 status=0','frame=12 ','src=26496','copy=26496','extra=0','pad=128','stride=3328','seq=35','hash=0x','actual=37','wrap=8023','tail=169','batch=27 ','mid=182 ','retired=60','idle=8','final=69','async=7 ','ok=1','cmd=6 status=0','global=0'):
            self.assertFalse(check(fixture().replace(key,key+'9',1))['validated'],key)

    def test_pending(self):
        self.assertEqual(check(fixture())['not_ready'],32)
        self.assertFalse(check(fixture().replace('seen=5 ready=0','seen=7 ready=0'))['validated'])
        self.assertTrue(check(fixture().replace('seen=5 ready=0','seen=7 ready=1'))['validated'])

    def test_device_order(self):
        # The wait helper prints its fence before the caller reports the snapshot.
        trace=fixture()
        fence=next(l for l in trace.splitlines(True) if 'fence=7 ' in l)
        snap=next(l for l in trace.splitlines(True) if 'async=7 ' in l)
        self.assertIn(fence+snap,trace)
        self.assertFalse(check(trace.replace(fence+snap,snap+fence))['validated'])
        self.assertFalse(check(trace.replace('slot=1','slot=0',1))['validated'])
        self.assertFalse(check(trace.replace('polls=1','polls=0',1))['validated'])
