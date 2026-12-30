import unittest
from manet_z62_cost import drag,filter_counts,thread_cost,blend_counts

class CostTests(unittest.TestCase):
    def test_blend(self):
        msg='manet-z63: rows=3 fixed=2 audits=33 bad=0 pixels=550'
        self.assertEqual(blend_counts(msg)['exact256'],2)
        for text in (msg+'\n'+msg,msg.replace('fixed=2','fixed=4'),msg.replace('33','30'),
                     msg.replace('550','542'),msg.replace('550','768'),msg.replace('bad=0','bad=1')):
            self.assertIn('error',blend_counts(text))

    def test_sampler(self):
        s='manet-z62: isolated=1 audit=36 bad=0 aligned=1 horizontal=1 vertical=1 both=1 pixels=320'
        self.assertEqual(filter_counts(s)['rows'],4)
        for x in (s+'\n'+s,s.replace('bad=0','bad=1'),s.replace('320','10'),s.replace('36','31')):
            self.assertIn('error',filter_counts(x))

    def test_cpu(self):
        phase=dict(held=dict(start_us=10000,stop_us=80000))
        log=dict(held=dict(complete=True),retained=[
            dict(start=2000,end=4000,event=1),dict(start=10100,end=10500,event=2),
            dict(start=10500,end=31500,event=3)])
        text='manet-z62: event=1 cpu=1876\nmanet-z62: event=3 cpu=5000'
        self.assertEqual(thread_cost(text,log,phase)['events'],
            [dict(event=3,offset=500,wall_us=21000,cpu_us=5000,other_us=16000)])
        for s in (text+'\n'+text,text.replace('5000','23000'),text.splitlines()[1]):
            self.assertIn('error',thread_cost(s,log,phase))

    def test_wait(self):
        phase=dict(held=dict(start_us=50000,stop_us=125000,updates=1))
        row=dict(frame=56,begin=82000,end=92000,render=8000,fence=1)
        data=dict(timing=dict(phases={8:phase},rows=[row]),timeline55=dict(errors=[],jobs=[]))
        msg=('manet-c30: submitR id=56 tid=654 same=1 at=82000 gap=70000 runnable=100 cpu=60 '
             'off=13000 ready=81900 run=81938 pri=54')
        result=drag(msg,data)
        self.assertEqual(result['submit']['first_wait_us'],31900)
        self.assertEqual(result['jobs'],0)
        self.assertIsNone(result['max_queue_us'])
        self.assertIsNone(drag(msg.replace('same=1','same=0'),data)['submit'])
        self.assertIsNone(drag(msg.replace('id=56','id=58'),data)['submit'])
