import unittest
from manet_var53c37j_log import check
class Rpc(unittest.TestCase):
    def test_pairs(self):
        a='rpc37 pid=69 i=0 id=70026 size=56 result=0 valid=0 transport=0 at=10\n'
        b='rpc37 pid=69 i=1 id=70126 size=44 result=0 valid=1 transport=0 at=24010\n'
        self.assertEqual(check(a+b+a+b)['rpc_pairs'],[dict(i=0,state='nonzero_id',code='0x00000000',ms=1)])
        for x in [a,b,a+b.replace('i=1','i=2'),a+b.replace('pid=69','pid=70'),a+b.replace('size=44','size=48')]:
            self.assertFalse(check(x)['rpc_balanced'])
        for src,dst,status in [('result=0','result=1','server_error'),('valid=1','valid=0','missing_id'),('transport=0','transport=1','send_error')]:
            self.assertEqual(check(a+b.replace(src,dst))['rpc_pairs'][0]['state'],status)

        more=check(a+b+b.replace('i=1','i=2')+a.replace('i=0','i=3')+b.replace('i=1','i=4'))
        self.assertFalse(more['rpc_balanced'])
        self.assertEqual([x['i'] for x in more['rpc_unpaired']],[2])
        self.assertEqual([x['i'] for x in more['rpc_pairs']],[0,3])

    def test_timing(self):
        a='rpc37 pid=69 i=0 id=70026 size=56 result=0 valid=0 transport=0 at=120000\n'
        b='rpc37 pid=69 i=1 id=70126 size=44 result=0 valid=0 transport=0 at=120240\n'
        reg='reg37 pid=69 n=1 type=3 list=-1 page=-1 usage=-1 props=0 errno=0 us=22 made=0 open=0 age=5 queue=1\n'
        self.assertTrue(check(a+b+reg)['touch_alignment'])
        self.assertFalse(check(a+b+reg.replace("made=0","made=1"))['touch_alignment'])
        self.assertFalse(check(a+b.replace("120240","360000")+reg)['touch_alignment'])
