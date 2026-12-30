import unittest
from manet_var53c37z16f1_log import startup

TRACE=('manet-z4a: prime ms=243901 due=244000 at=2400\n'
       'manet-z16f1: probe start=101 load=103 loaded=790 init=857 device=1500 queue=1710 commit=2000 returned=15550\n'
       'manet-z16f1: start polls=42 read=1 bytes=1605107 io=2000 open=95 enter=100 active=1\n')


class TestStartup(unittest.TestCase):
    def test_timings(self):
        v=startup(TRACE)
        self.assertTrue(v['verified'] and v['prefetched'])
        self.assertEqual(v['duration_us']['device_init'],643)
        self.assertEqual(v['duration_us']['dlopen'],687)
        self.assertEqual(v['commit_lead_us'],400)
        self.assertEqual(v['open_to_commit_us'],1905)
        self.assertEqual(sum(v['duration_us'].values()),15550-95)

    def test_optional_read(self):
        for s in [TRACE.replace('1605107','16384'),
                  TRACE.replace('read=1 bytes=1605107 io=2000','read=0 bytes=0 io=0')]:
            v=startup(s)
            self.assertTrue(v['verified'])
            self.assertFalse(v['prefetched'])

    def test_closed_or_late(self):
        self.assertFalse(startup(TRACE+TRACE)['verified'])
        self.assertFalse(startup('')['verified'])
        for before,after in [('read=1','read=0'),('active=1','active=0'),('at=2400','at=1900'),
                             ('device=1500','device=830'),('commit=2000','commit=0'),
                             ('1605107','1605108'),('polls=42','polls=14'),('polls=42','polls=581'),
                             ('open=95','open=105'),('returned=15550','returned=2200')]:
            self.assertFalse(startup(TRACE.replace(before,after))['verified'],before)


if __name__=='__main__':unittest.main()
