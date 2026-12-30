import unittest
from manet_var53c37e_log import check

class TestAck(unittest.TestCase):
    def test_acks(self):
        base='auto37 armed=99 reader=1\ngoodix: input stop x down=0 move=0 up=0 timeout=0\n'
        for i in range(1,4):
            base+=f'auto37 up={i-1} ms={100*i} count=26\nack37 pid=69 raw={26*i} merge={2*i} drop=0 wake=0 pass={24*i} down={i} move={22*i} up={i} fail=0 live=0 late=0 peak_us=100\n'
        self.assertTrue(check(base+base)['hid_verified'])
        for a,b in [('ack37','missing'),('up=3','up=2'),('fail=0','fail=1'),('raw=52','raw=51'),
                    ('live=0','live=1'),('reader=1','reader=0'),('drop=0','drop=1'),('pass=72','pass=73')]:
            with self.subTest(a=a):
                self.assertFalse(check(base.replace(a,b))['hid_verified'])
