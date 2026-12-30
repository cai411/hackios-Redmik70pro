import unittest
from test_manet_var53c37z15b_log import TRACE
from manet_var53c37z15b_log import timing
from manet_var53c37z20_log import layers, warmup, surface_import, retirement

class EarlyPrime(unittest.TestCase):
    def test_retire(self):
        sample="""manet-z18k: copy=13 dst=14 bytes=5963776 fence=7
manet-z19: readback=1490944 bad=0 guard=0 hash=e33359c5
manet-z10k: free=14 auto=0 live=11 refs=1
manet-z10k: free=13 auto=0 live=10 refs=1
manet-z20g: retired=1 objects=2 base=0 live=0 us=252371
manet-z20: begin offscreen=828x1792 row=3328
"""
        self.assertTrue(retirement(sample)['verified'])
        for a,b in [('free=14','free=13'),('dst=14','dst=13'),('auto=0','auto=1'),
                    ('live=0 us','live=1 us'),('objects=2','objects=1'),('retired=1','retired=0')]:
            self.assertFalse(retirement(sample.replace(a,b))['verified'])
        lines=sample.splitlines(True)
        self.assertFalse(retirement(''.join(lines[:3]+lines[4:]+lines[3:4]))['verified'])
        self.assertFalse(retirement(sample+sample)['verified'])

    def test_import(self):
        sample="""manet-z20: begin offscreen=828x1792 row=3328
manet-z20k: import=16 sid=61 bytes=5963776
manet-z18k: reserve=16 va=101438000 bytes=5963776
manet-z20: surface=61 imported=1
manet-z20k: drop=16 sid=61
manet-z10k: free=16 auto=0 live=10 refs=2
"""
        self.assertTrue(surface_import(sample)['released'])
        prefix=('MiniIOMobileFramebuffer: from one frame to the next: 7 times under 10 ms, '
                '49 under 18, 5 under 26, 3 under 35, 6 longer (the longest 75 ms); '
                'half under 17 ms, 95 in 100 under 52 ms; 24 pauses')
        line='manet-z20k: drop=16 sid=61'
        shared=sample.replace(line,prefix+line)
        self.assertTrue(surface_import(shared)['released'])
        for invalid in [shared+line,shared.replace(prefix,prefix[:-1]),
                        shared.replace('drop=16','drop=17'),shared.replace('sid=61\n','sid=62\n')]:
            self.assertFalse(surface_import(invalid)['released'])
        self.assertFalse(surface_import(sample.replace('auto=0','auto=1'))['released'])
        for old,new in [('surface=61','surface=62'),('va=101438000','va=101fff000'),
                        ('reserve=16','reserve=17'),('imported=1','imported=0')]:
            self.assertFalse(surface_import(sample.replace(old,new))['mapped'])
        self.assertFalse(surface_import(sample+sample)['mapped'])
        self.assertFalse(surface_import('--- kernel message buffer ---\n'+sample)['mapped'])

    def test_readiness(self):
        queue='manet-z16k: armed queue=2 width=828 height=1792 atlas=384x56\n'
        marker='manet-z20: ready prime plan=244000 ms=243080 due=244000\n'
        sample=TRACE.replace('manet-z4a: prime ms=243905',queue+marker+'manet-z4a: prime ms=243080')
        sample=sample.replace('at=97000','at=928000')
        self.assertTrue(timing(sample)['verified'])
        self.assertTrue(warmup(sample)['confirmed'])
        for item in [queue,marker,'manet-z4: ready at=1000\n']:
            self.assertFalse(timing(sample.replace(item,''))['verified'])
            self.assertFalse(timing(sample.replace(item,item+item))['verified'])
        for bad in [sample.replace('shown=56','shown=0'),sample.replace('read=16','read=0'),
                    sample.replace('ms=243080','ms=243081',1),sample.replace('ms=243080','ms=240999')]:
            self.assertFalse(timing(bad)['verified'])
            self.assertFalse(warmup(bad)['confirmed'])

    def test_offscreen_cannot_prove_presentation(self):
        rows=['begin offscreen=828x1792 row=3328','surface=5 imported=1','step=renderer status=test',
              'step=encoded status=test','tail=4 error=-','offscreen pixels=1483776 bad=0 padding=0 hash=0a87b921',
              'step=end status=test']
        sample=''.join('manet-z20: '+s+'\n' for s in rows)
        local=sample.replace('imported=1','imported=0\nmanet-z20: offscreen only, import unavailable test')
        for text in (sample,local):
            result=layers(text)
            self.assertTrue(result['offscreen_match'])
            self.assertEqual(result['imported'],text==sample)
            self.assertFalse(result['desktop_composition'])
            self.assertIsNone(result['presented_fps'])
        for text in (sample+sample,'--- kernel message buffer ---\n'+sample,
                     sample.replace('bad=0','bad=1'),sample.replace('tail=4','tail=5')):
            self.assertFalse(layers(text)['offscreen_match'])
