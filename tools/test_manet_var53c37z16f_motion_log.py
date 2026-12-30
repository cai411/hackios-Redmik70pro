import unittest
from unittest.mock import patch
import manet_z16f_motion as motion


class TestMotion(unittest.TestCase):
    def test_intervening_rows(self):
        group=[dict(frame=i,content=k) for i,k in enumerate(
            ('changed','idle','idle','unknown','fresh','idle','changed','idle'))]
        self.assertEqual(motion.atlas_range(group,1,6),
                         dict(frames=6,changed=1,idle=3,other=2,max_consecutive_idle=2))
        with self.assertRaises(ValueError):
            motion.atlas_range(group[:2]+group[3:],0,7)

    def test_pins(self):
        for name in ('REPEAT_LOG','REPEAT_JSON'):
            with patch.object(motion,name,'0'*64),self.assertRaises(ValueError):
                motion.stopped_repeat()

    def test_first_only(self):
        result=motion.build_report(True)
        self.assertFalse(result['eligible_for_pooling'])
        self.assertNotIn('z16f-a',result['runs'])
        stopped=result['excluded']['z16f-a']
        self.assertEqual((stopped['stop_ms'],stopped['gestures'],stopped['fps']),(245501,0,None))
        phases=result['runs']['z16f']['phases']
        self.assertEqual(phases[2]['changed_atlas_but_black_grid'],18)
        self.assertEqual(phases[2]['longest_same_grid']['atlas']['changed'],10)
        self.assertEqual(phases[8]['take_wait_pct'],2.83)
        longest=phases[9]['longest_same_grid']
        self.assertEqual((longest['first'],longest['last'],longest['span_us']),(2065,2098,576322))
        self.assertEqual(longest['atlas'],dict(frames=34,changed=6,idle=28,other=0,max_consecutive_idle=15))


if __name__=='__main__':
    unittest.main()
