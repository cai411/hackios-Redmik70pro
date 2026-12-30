"""Synthetic ordering, ownership and stale evidence tests."""
import unittest
from manet_var53c37z18_log import transfer,SPAN,SIZE

def evidence():
    def alloc(h,b,va):
        return f'manet-z10k: alloc={h} bytes={b} span={b}\nmanet-z18k: reserve={h} va={va:x} bytes={b}\n'
    def free(h,n):
        return (f'manet-z10k: unmap={h} lookups=2 hash={"1f576dc5" if h==7 else "00000000"}\n'+
                ('manet-z18k: released=0 total=0\n' if n==0 else '')+
                f'manet-z10k: free={h} auto=0 live={n} refs=1\n')
    return ("""manet-z9: done
manet-z18: start=888
manet-z18: loaded=1 instance=0
manet-z18: enumerate=0 count=1
manet-z18: vendor=5143 chip=43051401 driver=18 api=4211042 name=Turnip Adreno (TM) 750 (raytracing disabled)
manet-z18: family=0 flags=7 types=2 creating=1
manet-z8k: create=3
"""+alloc(4,32768,0x100000000)+alloc(5,131072,0x100008000)+alloc(6,16384,0x100028000)+
    'manet-z18: logical=0\nmanet-z18: graphics_queue=1\n'+alloc(7,16384,0x10002c000)+
    'manet-z18: buffer=16384 type=0 bad=0 cpu_hash=1f576dc5\n'+free(7,3)+
    f'manet-z18: transfer begin=1400 storage={SPAN} payload={SIZE}\n'+
    alloc(8,SPAN,0x10002c000)+alloc(9,SPAN,0x100800000)+
    f"""manet-z18: recorded=1 fence_before=1
manet-z18: copied=0 pixels=1490944 bad=0 guard=0
manet-gpu: c19 submit=7 bg=0xff317091 previous=6
manet-z18: blit=832x1792 ns=1234 stamp=7
manet-z18: copied=1 pixels=1490944 bad=0 guard=0
manet-z18: ticket=7 fence=7 reset=1 drain=1 removed=1 branch=0 irq=0
manet-z18k: copy=8 dst=9 bytes={SIZE} fence=7
manet-z18: submit=0 wait=0 fence_after=0 elapsed_us=12000
manet-z18: readback=1490944 bad=0 guard=0 hash=e33359c5
"""+free(9,4)+free(8,3)+free(6,2)+free(5,1)+free(4,0)+
    """manet-z8k: retire=3 auto=0
manet-z18: query=2 info=2 queues=1 alloc=6 cpu=6 stage=6 unmap=6 free=6 close=1 status=0
manet-z18: finished=1 elapsed_us=400000 vk_transfer_verified=1
""")

class TransferTest(unittest.TestCase):
    def test_joined_allocator(self):
        marker='manet-z10k: alloc=9'
        prefix='MiniIOMobileFramebuffer: from one frame to the next: 12 times under 10 ms; 25 pause'
        r=transfer(evidence().replace(marker,prefix+marker))
        self.assertTrue(r['verified'],r.get('error'))
        self.assertEqual(r['joined_allocations'],1)
        for invalid in ['arbitrary text ', '[  32.204]: ', prefix+'foo']:
            self.assertFalse(transfer(evidence().replace(marker,invalid+marker))['verified'])

    def test_good(self):
        for s in [evidence(),evidence().replace('\n','\r\n')]:
            t=transfer(s)
            self.assertTrue(t['verified'],t.get('error'))
            self.assertFalse(t['full_ca'])
            self.assertEqual(t['peak_slots'],5)

    def test_bad(self):
        s=evidence()
        for a,b in [('fence_before=1','fence_before=0'),('stamp=7','stamp=6'),('fence_after=0','fence_after=1'),
                    ('unmap=6 free=6','unmap=5 free=6'),('released=0','released=1'),('guard=0','guard=1'),
                    ('copy=8 dst=9','copy=8 dst=8'),('copy=8','copy=5'),('hash=e33359c5','hash=00000000'),
                    ('va=100800000','va=100030000'),('va=100800000','va=101ff0000'),
                    ('auto=0','auto=1'),('refs=1','refs=2'),('driver=18','driver=2'),('drain=1','drain=0'),
                    ('blit=832x1792','blit=828x1792'),('submit=7','submit=6'),('vk_transfer_verified=1','vk_transfer_verified=0')]:
            with self.subTest(a=a):
                self.assertIn(a,s)
                self.assertFalse(transfer(s.replace(a,b))['verified'])
        self.assertFalse(transfer(s+s)['verified'])
        self.assertFalse(transfer('--- kernel message buffer ---\n'+s)['verified'])
