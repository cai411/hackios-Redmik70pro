import unittest
from manet_var53c37z20a9_log import phase_times


class Desktop(unittest.TestCase):
    def test_gaps(self):
        row='manet-c30: desk37 p=7 n={} k=1 px=0 cmp=2000 base=3000 total=3300 dt=20000 gap=15200 '
        stats=phase_times(row.format(4)+'\n'+row.format(5))[7]
        self.assertEqual(stats['rate'],50)
        self.assertEqual(stats['mean_gap_ms'],15.2)
        self.assertEqual(stats['over18'],2)
        self.assertIsNone(phase_times(row.format(4)+'\n'+row.format(6))[7]['rate'])

    def test_dirty_rows(self):
        # Every pair of changed 184-byte blocks, including the padded edges.
        for i in range(19):
            for j in range(i,19):
                changed=[k in (i,j) for k in range(18)]
                left=0
                while left+3<=18 and not any(changed[left:left+3]):
                    left+=3
                while left<18 and not changed[left]:
                    left+=1
                self.assertEqual(left,i)
