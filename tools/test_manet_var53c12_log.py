import unittest
from manet_var53c12_log import check,expected,frames

def fixture():
    return ''.join('manet-gpu: '+p.replace(r'\d+','1').replace('(?:0|0x400)','0x400').replace(r'\w+','0x1')+'\n' for p in expected())

class Surface(unittest.TestCase):
    def test_complete(self):
        r=check(fixture())
        self.assertTrue(r['validated'])
        self.assertEqual((r['frames'],r['fences'],r['halt'],r['off']),(16,37,False,False))
        self.assertEqual(len(set(frames())),16)
    def test_bad(self):
        for key in ('cmd=5 status=0','frame=12 ','src=1656','copy=1656','extra=0','pad=8','stride=3328','seq=35','hash=0x','actual=37','wait=7 ','done=1','cmd=6 status=0','global=0'):
            self.assertFalse(check(fixture().replace(key,key+'9',1))['validated'],key)
