import unittest
from unittest.mock import patch
import manet_var53c37z16d_log as d

TRACE = ''.join(
    f'manet-z16d: row {g} {k} 0 1 36 32 0 25 3 99 22 452 201\n'
    for g in (0,8,9) for k in range(6)
) + ''.join(f'manet-z16d: miss {g} 8 1 22 1 22 17\n' for g in (0,8,9)) + (
    'manet-z16d: renderer=127 rows=18 misses=3\n')
GPU = (
    'manet-z16d: batch=1 count=2 linear=1 src=101 sourceSid=301 seq=1 f=101 sid=301 fence=14337\n'
    'manet-z16d: batch=2 count=0 linear=0 src=0 sourceSid=0 seq=0 f=0 sid=0 fence=0\n'
    'manet-z16d: batch=3 count=1 linear=0 src=102 sourceSid=302 seq=3 f=103 sid=303 fence=14339\n'
    'manet-z16d: queued=3 drained=3 captured=5 paired=1 linear=1 dropped=2 pending=0 cpu=2304 reused=256\n')
REPORT = dict(
    blend_z16b=dict(verified=True,user=dict(sent=3,recv=3,exact=3,eligible=10,hits=1),gpu=dict(rows=3)),
    stream_with_prime=dict(
        jobs={i:dict(f=100+i,sid=300+i,fence=14336+i,bad=0,guard=0) for i in range(1,4)},
        shown={i:dict(used=i) for i in range(1,4)}))


class Sampling(unittest.TestCase):
    def test_real_tail(self):
        samples=d.rows(TRACE)
        self.assertTrue(samples['verified'])
        self.assertEqual(samples['groups']['down']['sampler']['pixels'],990)
        self.assertEqual(samples['groups']['down_drag']['projected']['skip'],1)

    def test_error(self):
        for key,value in (('renderer=127','renderer=63'),('rows=18','rows=17'),('32 0','31 0'),
                          ('32 0','32 1'),('99 22','193 22'),('25 3','16 3'),('miss 9','miss 8'),
                          ('1 22 1','1 20 1'),('1 22 1','1 22 0'),('36 32','33 32'),
                          (' 0 1 36',' 0 3 36'),(' 0 1 36',' 0 4 36'),('miss 0 8','miss 0 9')):
            self.assertFalse(d.rows(TRACE.replace(key,value,1))['verified'],key)
        self.assertFalse(d.rows(TRACE+TRACE)['verified'])

    def test_pairs(self):
        a=d.batches(GPU,REPORT)
        self.assertTrue(a['verified'] and a['paired'])
        self.assertEqual(a['gpu_checked_pixels'],768)
        self.assertEqual(a['gpu_reused_pixels'],256)
        self.assertFalse(a['full_layer_tree'])

    def test_corruption(self):
        for key,value in (('drained=3','drained=2'),('batch=2','batch=1'),('linear=0 src=0','linear=1 src=0'),
                          ('seq=3','seq=2'),('sourceSid=302','sourceSid=301'),('sid=303','sid=302'),
                          ('f=103','f=104'),('14339','14337'),('pending=0','pending=1'),('reused=256','reused=0'),
                          ('cpu=2304','cpu=1280'),('paired=1','paired=2'),('dropped=2','dropped=1')):
            self.assertFalse(d.batches(GPU.replace(key,value,1),REPORT)['verified'],key)

    def test_joint(self):
        for old,gain,fps,late,timed,passed in (
                (True,True,13,.9,True,True),(False,True,13,.9,True,False),
                (True,False,13,.9,True,False),(True,True,12.585,.9,True,False),
                (True,True,13,1.,True,False),(True,True,13,.9,False,False)):
            prior=dict(REPORT,display_cadence=dict(down_drag=dict(fps=fps,slow_fraction=late)),
                       reference_z15b={},verified_z16b=old and gain,functional_z16b=old)
            with patch.object(d,'previous',return_value=prior),patch.object(d,'improved',return_value=gain),\
                    patch('manet_z16d_waits.analyze',return_value=dict(verified=timed)):
                self.assertEqual(d.check(TRACE+GPU)['verified_z16d'],passed)
                self.assertFalse(d.check(TRACE)['verified_z16d'])


if __name__=='__main__':
    unittest.main()
