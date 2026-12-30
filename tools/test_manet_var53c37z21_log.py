"""No counter, duplicated capture, or unmatched frame alone proves CA use."""
import unittest
from manet_z21_analysis import analyze

class TestCA21(unittest.TestCase):
    text="""manet-z16b: eligible=800 neon=799 bad=0 sent=1 recv=1 exact=1 reject=0 hits=1
manet-z16f: CA21 live 1 1 20737 4 130 1 0 1002 1080
manet-z16f: CA21 live 2 0 0 0 60 0 16 1100 6100
manet-z16f: CA21 bank 1 3 305 10 700
manet-z16f: CA21 user tried=2 used=1 banks=1 mixed=700 ready=78 hits=10 bad=0 err=0 served=11 total=811 sampled=93 state=0
manet-c30: CA21 k served=1 mixed=130 timeout=1 banks=1 done=1 pixels=700
"""
    def sample(self,text=None,valid=True,layers=1,triple=False):
        trace=[(dict(m=1,l=layers,n=3,f=305,s=10,c=layers+1,e=14339),dict(p=4,begin=1000,end=1090))]
        return analyze(text if text!=None else self.text,trace,valid,triple=triple)
    def test_stack(self):
        addon='manet-z16f: CA21A stack 1 1 1 97 300\nmanet-c30: CA21A k stacks=1 shared=97\n'
        r=self.sample(self.text+addon,triple=True)
        self.assertTrue(r['stacks']['verified'])
        self.assertEqual(r['stacks']['shared_pixels'],97)
        self.assertEqual(r['max_surface_layers'],1)
        self.assertEqual(r['full_surface_multilayer_swaps'],0)
        for bad in ('',addon*2,addon.replace('1 1 1','1 2 1'),addon.replace('97 300','131 300'),
                    addon.replace('97 300','97 1001'),addon.replace('shared=97','shared=98'),
                    addon.replace('stacks=1','stacks=0'),addon.replace('stack 1','stack 0')):
            with self.subTest(bad=bad):
                self.assertFalse(self.sample(self.text+bad,triple=True)['stacks']['verified'])
    def test_stack_not_adopted(self):
        addon='manet-z16f: CA21A stack 2 0 0 50 100\nmanet-c30: CA21A k stacks=0 shared=0\n'
        r=self.sample(self.text+addon,triple=True)
        self.assertTrue(r['direct_confirmed'])
        self.assertFalse(r['stacks']['verified'])
    def test_direct_and_reused(self):
        s=self.sample()
        self.assertEqual(s['errors'],[])
        self.assertTrue(s['direct_confirmed'] and s['cache_confirmed'])
        self.assertEqual(s['same_interval_changed_frames'],1)
        self.assertEqual(s['correlated_async_rows'],78)
        self.assertEqual(s['direct_max_us'],78)
        self.assertEqual(s['full_surface_multilayer_swaps'],0)
        self.assertEqual(self.sample(layers=3)['full_surface_multilayer_swaps'],1)
        self.assertIsNone(s['panel_fps'])
    def test_not_a_frame(self):
        for replacement in ('980 1080','1002 1091'):
            s=self.sample(self.text.replace('1002 1080',replacement))
            self.assertEqual(s['same_interval_changed_frames'],0)
            self.assertEqual(s['direct_rows'],1)
    def test_no_replay(self):
        for text in ('',self.text*2,self.text.split('CA21 k')[0],self.text.split('CA21 user')[0]):
            self.assertFalse(self.sample(text)['direct_confirmed'])
        self.assertFalse(self.sample(valid=False)['cache_confirmed'])
    def test_tampered(self):
        for x,y in [('20737','20738'),('20737','0'),('1 1 20737','2 1 20737'),
            ('1 0 1002 1080','1 0 1100 1080'),('4 130','0 130'),('4 130','4 0'),
            ('3 305 10','4 305 10'),('3 305 10','3 306 10'),('3 305 10','3 305 12'),
            ('3 305 10 700','3 305 10 701'),('ready=78','ready=79'),
            ('bad=0','bad=1'),('timeout=1','timeout=2'),('pixels=700','pixels=699'),
            ('eligible=800','eligible=801'),('used=1','used=2'),('hits=10','hits=9'),
            ('sampled=93','sampled=77'),('err=0','err=1'),('done=1','done=0')]:
            with self.subTest(x=x,y=y):
                self.assertTrue(self.sample(self.text.replace(x,y))['errors'])
    def test_timeout_did_not_publish(self):
        s=self.sample(self.text.replace('served=1 mixed=130','served=2 mixed=190'))
        self.assertTrue(s['direct_confirmed'])
        self.assertEqual(s['direct_rows'],1)
    def test_cache_only(self):
        text=self.text.replace('1 1 20737 4 130 1 0','1 0 0 0 130 0 16').replace('used=1','used=0')
        text=text.replace('served=11 total=811','served=10 total=810')
        text=text.replace('served=1 mixed=130 timeout=1','served=0 mixed=0 timeout=2')
        s=self.sample(text)
        self.assertFalse(s['direct_confirmed'])
        self.assertTrue(s['cache_confirmed'])

if __name__=='__main__':unittest.main()
