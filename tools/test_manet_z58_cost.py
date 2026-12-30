import unittest
from manet_z58_cost import profile
class Cost(unittest.TestCase):
    text=''.join(f'manet-z58: desktop={i} calls=1 observed=1 elapsed=105 lead=1 body=100 tail=4 peak=105 slow=0\n' for i in (0,1))
    text+='manet-z58: target=0 op=6 wide=1 calls=1 pixels=96 us=70\n'
    def test_balance(self):
        p=profile(self.text)
        self.assertEqual(p[0]['remaining'],30)
        self.assertEqual(p[0]['ops'][0]['name'],'Sover')
        self.assertEqual(p[1]['covered'],0)
    def test_reject(self):
        for s in (self.text*2,self.text.replace('96','95'),self.text.replace('us=70','us=110'),self.text.replace('lead=1','lead=0')):
            with self.assertRaises(ValueError):profile(s)
