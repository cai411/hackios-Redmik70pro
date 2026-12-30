import unittest
from unittest.mock import patch
import manet_var53c37z16c_log as zc

trace="manet-z16c: renderer=127\n"+''.join(
    f'manet-z16c: group={g} kind={k} calls=36 verify=32 bad=0 fast=3 pixels=768 skip=1 orig=128 opt=64\n'
    for g in (0,8,9) for k in range(6))

class TestSampling(unittest.TestCase):
    def test_counts(self):
        r=zc.rows(trace)
        self.assertTrue(r['verified'])
        self.assertEqual(r['groups']['down']['sampler']['pixels'],7680)
        self.assertEqual(r['groups']['gestures']['matrix']['fast'],9)
    def test_broken_counters(self):
        for key,value in [('renderer=127','renderer=63'),('verify=32','verify=31'),('bad=0','bad=1'),
                          ('pixels=768','pixels=772'),('skip=1','skip=0'),('kind=1','kind=0'),
                          ('group=8','group=7'),('orig=128','orig=0')]:
            self.assertFalse(zc.rows(trace.replace(key,value,1))['verified'],key)
        self.assertFalse(zc.rows(trace+trace)['verified'])
    def test_actual_drag_required(self):
        for g in (8,9):
            empty='\n'.join(line.replace('fast=3 pixels=768 skip=1','fast=0 pixels=0 skip=4')
                            if f'group={g}' in line and 'kind=5' not in line else line
                            for line in trace.splitlines())
            self.assertFalse(zc.rows(empty)['verified'])
    def test_prior_gates(self):
        for ok,perf in ((True,False),(True,True),(False,True)):
            prior=dict(verified_z16b=ok and perf,functional_z16b=ok,display_cadence={},reference_z15b={})
            with patch.object(zc,'previous',return_value=prior),patch.object(zc,'improved',return_value=perf):
                self.assertEqual(zc.check(trace)['verified_z16c'],ok and perf)
                self.assertFalse(zc.check('')['verified_z16c'])
if __name__=='__main__':unittest.main()
