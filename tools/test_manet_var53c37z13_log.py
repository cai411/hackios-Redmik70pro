import unittest
from manet_var53c37z11_log import copy_evidence
from manet_var53c37z12_log import submission
from test_manet_var53c37z12_log import TRACE as AUX

TRACE = AUX.replace('16384', '131072').replace('pages=4 ', 'pages=32 ')
TRACE = TRACE.replace('1001bc000', '1001a0000').replace('0681caa5', 'a1108aa5')
TRACE = TRACE.replace('manet-z12u: ib=1001a0000 bytes=576 before_reject=1 invalid_reject=1',
                      'manet-z13: cb=NMV2CommandBuffer encoder=NMV2BlitCommandEncoder ib=1001a0000\n'
                      'manet-z13: commit bytes=98304 offset=16384 before=0')
TRACE = TRACE.replace('manet-z12u: submit=0 reply=8 fence=5\n', '')
TRACE = TRACE.replace('manet-z12u: poll=0 wait=0 future_reject=1 replay_reject=1',
                      'manet-z13: completed=4 error=0 rust_fence=5')
TRACE = TRACE.replace('manet-z11u: rc=0 close=0', 'manet-z13: rc=0')


def valid(text):
    return submission(text, dedicated=True, metal=True)['verified'] and copy_evidence(text, metal=True)['verified']


class MetalCommit(unittest.TestCase):
    def test_complete(self):
        self.assertTrue(valid(TRACE))
        self.assertFalse(valid(AUX))
        self.assertFalse(valid(TRACE + TRACE))
        for row in TRACE.splitlines():
            self.assertFalse(valid(TRACE.replace(row+'\n','',1)), row)

    def test_completion(self):
        for field in ['rust_fence=5', 'completed=4', 'error=0', 'actual=5', 'method=21', 'before=0']:
            self.assertFalse(valid(TRACE.replace(field,field+'1')), field)
