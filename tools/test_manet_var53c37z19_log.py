import unittest
from manet_var53c37z19_log import metal,SIZE,SPAN

S=f"""manet-z9: done
manet-z19: start=1
manet-z19: loaded=1 runtime={'a'*32} at=2
manet-z8k: create=3
manet-z19: device=Turnip Adreno (TM) 750 class=NBDevice at=3
manet-z18k: reserve=8 va=100040000 bytes={SPAN}
manet-z18k: reserve=9 va=100800000 bytes={SPAN}
manet-z19: blit={SIZE} before=0
manet-z18: copied=0 pixels=1490944 bad=0 guard=0
manet-gpu: c19 submit=7 bg=0xff317091 previous=6
manet-z18: blit=832x1792 ns=810000 stamp=7
manet-z18: copied=1 pixels=1490944 bad=0 guard=0
manet-z18: ticket=7 fence=7 reset=1 drain=1 removed=1 branch=0 irq=0
manet-z18k: copy=8 dst=9 bytes={SIZE} fence=7
manet-z19: after=4 elapsed_us=12700 status=ok
manet-z19: readback=1490944 bad=0 guard=0 hash=e33359c5
manet-z19: finished=1
"""

class MetalTest(unittest.TestCase):
    def test_clipped_frame_stats_before_copy_completion(self):
        prefix=('MiniIOMobileFramebuffer: from one frame to the next: 8 times under 10 ms, '
                '70 under 18, 7 under 26, 4 under 35, 8 longer (the longest 85 ms); '
                'half under 17 ms, 95 in 100 under 51 ms; 22 pauses')
        line='manet-z18: copied=1 pixels=1490944 bad=0 guard=0'
        sample=S.replace(line,prefix+line)
        self.assertEqual(len(prefix),191)
        for newline in ('\n','\r\n'):
            result=metal(sample.replace('\n',newline))
            self.assertTrue(result['verified'],result.get('error'))
            self.assertEqual(result['joined_completion_lines'],1)
            self.assertEqual(result['joined_copy_lines'],0)
        for a,b in ((prefix,prefix+' '),(prefix,prefix[:-1]),('times under','times above'),
                    ('copied=1','copied=0'),('1490944','1490943'),('bad=0','bad=1'),
                    ('guard=0','guard=1'),(line,line+' extra')):
            self.assertFalse(metal(sample.replace(a,b))['verified'],a)
        for other in ('',prefix,'unknown: '):
            self.assertFalse(metal(sample+other+line+'\n')['verified'])
        self.assertFalse(metal(S.replace(line,'')+'--- kernel message buffer ---\n'+prefix+line+'\n')['verified'])
        self.assertFalse(metal(S.replace(line,'').replace('manet-z9: done',prefix+line+'\nmanet-z9: done'))['verified'])
    def test_frame_stats_before_load_and_elapsed(self):
        prefix=('MiniIOMobileFramebuffer: from one frame to the next: 13 times under 10 ms, '
                '63 under 18, 10 under 26, 8 under 35, 35 longer (the longest 61 ms); '
                'half under 17 ms, 95 in 100 under 51 ms; 11 pau')
        suffix=('MiniIOMobileFramebuffer: from one frame to the next: 9 times under 10 ms, '
                '55 under 18, 8 under 26, 1 under 35, 4 longer (the longest 59 ms); '
                'half under 17 ms, 95 in 100 under 36 ms; 26 pauses')
        sample=S.replace('manet-z19: loaded=',prefix+'manet-z19: loaded=').replace(
            'manet-z19: after=',suffix+'manet-z19: after=').replace(
            'status=ok','status=c1/0 d1 p0 x0 R0 D0 F0 M0 C0 B1  | ')
        result=metal(sample)
        self.assertTrue(result['verified'],result.get('error'))
        self.assertEqual(result['joined_copy_lines'],2)
        for a,b in ((prefix,prefix+'s'),(suffix,suffix[:-1]),('times under','times above'),
                    ('c1/0','c1/1'),('loaded=1','loaded=0'),('after=4','after=3')):
            self.assertFalse(metal(sample.replace(a,b))['verified'])
        self.assertFalse(metal(sample+sample.splitlines(True)[2])['verified'])
        self.assertFalse(metal('--- kernel message buffer ---\n'+sample)['verified'])
    def test_clipped_device_line(self):
        prefix='MiniIOMobileFramebuffer: from one frame to the next: '.ljust(191,'1')
        sample=S.replace('manet-z19: device=',prefix+'manet-z19: device=').replace(
            '750 class=NBDevice','750 (raytracing disabled) class=NativeBridgeMetalDevice')
        self.assertTrue(metal(sample)['verified'])
        for altered in [prefix[1:],prefix+'1','x'*191]:
            self.assertFalse(metal(sample.replace(prefix,altered))['verified'])
        self.assertFalse(metal('--- kernel message buffer ---\n'+sample)['verified'])
    def test_device_refusal(self):
        first=S.split('manet-z8k:')[0]+'manet-z19: device failed '+('a'*240)+'\n'
        result=metal(first+'manet-z19: detail offset=240 extra\n')
        self.assertFalse(result['verified'])
        self.assertEqual(result['device_error'],'a'*240+'extra')
        self.assertEqual(metal(first+'manet-z19: detail offset=480 extra\n')['error'],
                         'incomplete device error')
    def test_copy_only(self):
        for s in [S,S.replace('\n','\r\n')]:
            r=metal(s)
            self.assertTrue(r['verified'],r.get('error'))
            self.assertFalse(r['full_ca'])
            self.assertIsNone(r['presented_fps'])
    def test_incomplete(self):
        for a,b in [('before=0','before=4'),('after=4','after=5'),('hash=e33359c5','hash=eeeeeeee'),
                    ('copy=8','copy=9'),('reserve=8','reserve=10'),('stamp=7','stamp=6'),
                    ('guard=0','guard=1'),('drain=1','drain=0'),('finished=1','finished=0'),
                    ('manet-z19: blit','manet-z10k: free=8 auto=0 live=1 refs=1\nmanet-z19: blit')]:
            self.assertFalse(metal(S.replace(a,b))['verified'],a)
        self.assertFalse(metal(S+S)['verified'])
        self.assertFalse(metal('--- kernel message buffer ---\n'+S)['verified'])
