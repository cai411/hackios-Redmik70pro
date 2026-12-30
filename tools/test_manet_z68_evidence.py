import unittest
from manet_z68_evidence import native,KEYS


def row(step,**values):
    return 'manet-z68: step=%d '%step+' '.join(k+'='+str(values.get(k,0)) for k in KEYS)+'\n'


class Counters(unittest.TestCase):
    def test_window(self):
        result=native(row(0,draw=2)+row(1,draw=4,submit=1,reject=1)+
                      'manet-z68: i=1 kind=driver a=0 b=0 c=0 rc=-2 failed\n'+
                      'manet-z64: route=native library=1 pipeline=1\n')
        self.assertEqual(result['during_presenter']['draw'],2)
        self.assertEqual(result['during_presenter']['accept'],0)
        self.assertEqual(result['notes'][0]['message'],'failed')
    def test_invalid(self):
        for text in ('',row(1),row(0)*2+row(1),row(0,draw=1)+row(1),row(0)+row(1,submit=1)):
            self.assertIsNone(native(text)['during_presenter'])
    def test_gestures(self):
        text='manet-c30: auto37 up=0 ms=130 count=26\nmanet-c30: ack37 pid=1 raw=26 pass=26 fail=0\n'
        self.assertEqual(native(text)['gesture_events'],[('26','0')])
        self.assertEqual(native(text)['gestures'],[0])
