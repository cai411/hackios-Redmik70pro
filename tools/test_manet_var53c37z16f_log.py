import copy
import unittest
import manet_var53c37z16f_log as f
from manet_var53c37z16e_log import reference
from manet_var53c37z16_log import baseline


class Z16F(unittest.TestCase):
    def test_kernels(self):
        s='manet-z16f: enabled=7 bins=3 rejects=0\n'
        for i in range(3):
            t='4 3 1 1' if i else '0 0 0 0'
            s+=f'manet-z16f: op 8 {i} 2 36 32 0 30 4 1024 0 400 120 {t}\n'
        self.assertTrue(f.kernels(s)['verified'])
        for a,b in [('4 3 1 1','4 3 0 1'),('400','0'),('8 1','8 2'),('1024','1025'),
                    ('32 0','32 1'),('7 bins','3 bins'),('36 32','36 31'),('4 3 1','4 4 1')]:
            self.assertFalse(f.kernels(s.replace(a,b,1))['verified'],a)
        self.assertFalse(f.kernels(s+s)['verified'])

    def test_worker(self):
        s=('manet-z16f: service gaps=1 other=1 timed=0 distinct=2 same=0 wait=1 late=1 '
           'total=15500 peak=12000 age=1000 pair=15\nmanet-z16f: states 1 0 1 2 2 0\n')
        d=dict(transport_z16e=dict(client=dict(thread=0,poll=6,valid=4),verified=True),
               batch_z16e=dict(totals=dict(paired=2),batches=[dict(src=8,count=2),dict(src=9,count=2)]),
               waits_z16e=dict(rows=[dict(phase=8,frame=8),dict(phase=9,frame=9)]))
        self.assertTrue(f.service(s,d)['verified'])
        for a,b in [('gaps=1','gaps=3'),('15500','10000'),('distinct=2','distinct=1'),('2 2','2 3')]:
            self.assertFalse(f.service(s.replace(a,b),d)['verified'])
        d['transport_z16e']['verified']=False
        self.assertFalse(f.service(s,d)['verified'])

    def test_controls(self):
        refs=baseline(),reference(),f.reference_e()
        e=refs[-1]
        self.assertEqual((e['gestures']['n'],e['down']['n']),(902,146))
        good=copy.deepcopy(e)
        for k in ('gestures','down'):
            good[k].update(fps=45,slow_fraction=.02)
            good[k]['dt_us']['p95']=22000
        self.assertTrue(all(f.performance(good,*refs).values()))
        for tag,ref in zip(('z15b','z16d','z16e'),refs):
            for k in ('gestures','down'):
                for field in ('slow_fraction','fps','dt_us'):
                    r=copy.deepcopy(good)
                    r[k][field]=ref[k][field]
                    self.assertFalse(f.performance(r,*refs)[tag])


if __name__=='__main__':unittest.main()
