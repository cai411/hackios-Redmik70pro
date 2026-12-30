import unittest

from manet_var53c37z11_log import copy_evidence
from manet_var53c37z12_log import submission
from test_manet_var53c37z10_log import TRACE as BUFFERS
from test_manet_var53c37z11_log import TRACE as COPY

START = BUFFERS.split('manet-z10: a=')[0].replace('100000000','1001e0000').replace('100020000','1001c0000')
SUBMIT = """manet-z10k: alloc=3 bytes=16384 span=16384
manet-z10k: stage=3 va=1001bc000 pages=4 published=0
manet-z12u: ib=1001bc000 bytes=576 before_reject=1 invalid_reject=1
manet-z12k: method=21 queue=2 seq=1 ib=3 bytes=576 accesses=2 snapshot=1
"""
REPLY = """manet-z12k: reply=5 bytes=8
manet-z12u: submit=0 reply=8 fence=5
manet-z12k: wait=5 timeout=0 retired=1
manet-z12k: wait=5 timeout=1000000000 retired=1
manet-z12u: poll=0 wait=0 future_reject=1 replay_reject=1
"""
UNMAP = """manet-z10k: unmap=3 lookups=2 hash=0681caa5
manet-z10k: free=3 auto=0 live=2 refs=1
manet-z10k: unmap=1 lookups=2 hash=e59e1dc5
manet-z10k: free=1 auto=0 live=1 refs=1
manet-z10k: unmap=2 lookups=2 hash=a19e1dc5
"""
TRACE = START + COPY.replace('manet-z11: after=0',SUBMIT+'manet-z11: after=0').replace(
    'manet-z11u:',REPLY+'manet-z11u:').replace('manet-z10k: tables',UNMAP+'manet-z10k: tables').replace(
    'manet-z9: freed','manet-z10k: free=2 auto=0 live=0 refs=1\nmanet-z9: freed')


def verified(trace):
    return submission(trace)['verified'] and copy_evidence(trace)['verified']


class Fence(unittest.TestCase):
    def test_dedicated(self):
        trace = TRACE.replace('16384', '131072').replace('pages=4 ', 'pages=32 ')
        trace = trace.replace('1001bc000', '1001a0000').replace('0681caa5', 'a1108aa5')
        self.assertTrue(submission(trace, dedicated=True)['verified'])
        self.assertFalse(submission(trace)['verified'])
        self.assertFalse(submission(TRACE, dedicated=True)['verified'])
        self.assertFalse(submission(trace.replace('1001a0000', '1001a1000'), dedicated=True)['verified'])
        self.assertFalse(submission(trace.replace('a1108aa5', '7f6a8aa5'), dedicated=True)['verified'])

    def test_proof(self):
        self.assertTrue(verified(TRACE))
        self.assertFalse(verified(COPY))
        self.assertFalse(verified(TRACE+TRACE))
        for line in TRACE.splitlines():
            self.assertFalse(verified(TRACE.replace(line+'\n','',1)),line)

    def test_integrity(self):
        for old,new in [('before_reject=1','before_reject=0'),('invalid_reject=1','invalid_reject=0'),
                        ('future_reject=1','future_reject=0'),('replay_reject=1','replay_reject=0'),
                        ('wait=5','wait=6'),('1001bc000','1001c0000'),('0681caa5','0681caa6'),
                        ('reply=8','reply=4'),('live=0','live=1'),('actual=5','actual=4')]:
            self.assertFalse(verified(TRACE.replace(old,new)),old)
        self.assertFalse(verified(TRACE.replace(REPLY,'')+REPLY))
