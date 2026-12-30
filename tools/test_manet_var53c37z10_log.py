import unittest
from manet_var53c37z10_log import buffers,digest
from manet_var53c37z9_log import discovery
from test_manet_var53c37z9_log import TRACE as DEVICE

A,B=digest(0x53100000),digest(0x75100000)
TRACE=f"""manet-z10: begin bytes=131072
manet-z10k: alloc=1 bytes=131072 span=131072
manet-z10k: stage=1 va=100000000 pages=32 published=0
manet-z10k: alloc=2 bytes=131072 span=131072
manet-z10k: stage=2 va=100020000 pages=32 published=0
manet-z10: a=1 b=1 cpu=1 va=100000000,100020000
manet-z10: words=65536 dirty=0 bad=0 hash={A},{B}
manet-z10: objects_released=1,1
manet-z10k: unmap=2 lookups=2 hash={B}
manet-z10k: free=2 auto=0 live=1 refs=1
manet-z10k: unmap=1 lookups=2 hash={A}
manet-z10k: tables_released=1 remaining=0
manet-z10k: free=1 auto=0 live=0 refs=1
"""

class NativeBuffers(unittest.TestCase):
    def test_two_views(self):
        self.assertTrue(buffers(TRACE)['verified'])
        self.assertFalse(buffers(DEVICE)['verified'])
        self.assertTrue(discovery(DEVICE.replace('bo=0','bo=262144'),262144)['verified'])
        self.assertFalse(discovery(DEVICE,262144)['verified'])

    def test_order(self):
        self.assertFalse(buffers(TRACE+TRACE)['verified'])
        self.assertFalse(buffers('\n'.join(reversed(TRACE.splitlines())))['verified'])
        for row in TRACE.splitlines():
            self.assertFalse(buffers(TRACE.replace(row,''))['verified'],row)

    def test_invalid(self):
        for a,b in [('100020000','100001000'),('100020000','100200000'),('100020000','100020001'),
                    ('dirty=0','dirty=1'),('bad=0','bad=1'),('published=0','published=1'),
                    ('refs=1','refs=2'),('remaining=0','remaining=1'),('auto=0','auto=1'),
                    ('lookups=2','lookups=1'),('cpu=1','cpu=0'),(A,B),(B,A)]:
            self.assertFalse(buffers(TRACE.replace(a,b))['verified'],a)

    def test_hash_swap(self):
        self.assertFalse(buffers(TRACE.replace(f'unmap=2 lookups=2 hash={B}',
                                                f'unmap=2 lookups=2 hash={A}'))['verified'])
