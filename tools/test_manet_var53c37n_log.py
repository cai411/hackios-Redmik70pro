import unittest
from manet_var53c37n_log import right

sample = """[  1.000000]: manet-c30: auto37 up=2 ms=7 count=26
sync37 n=1 due=1000010 sent=1000060 rc=0
sync37 n=2 due=1016670 sent=1016680 rc=0
sync37 n=3 due=1033330 sent=1033340 rc=0
sync37 n=4 due=1049990 sent=1050000 rc=0
sync37 n=5 due=1066650 sent=1066660 rc=0
desk37 p=7 n=50 k=1 px=200 dt=61000 gap=60000 begin=1061000 end=1061500 done=1062000
"""


class Right(unittest.TestCase):
    def test_split(self):
        r=right(sample+sample)
        f=r['longest'][0]
        self.assertTrue(f['covered'])
        self.assertEqual((r['late'],len(f['sends']),f['before_begin'],f['swap'],f['after_end']),(1,3,60000,500,500))

    def test_missing(self):
        self.assertIsNone(right(''))
        self.assertFalse(right(sample.replace('sync37 n=2','missing'))['longest'][0]['covered'])

    def test_error(self):
        self.assertEqual(right(sample.replace('rc=0','rc=1',1))['errors'],1)
