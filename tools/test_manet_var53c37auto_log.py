import unittest
from manet_var53c37auto_log import check

class TestAuto(unittest.TestCase):
    def test_queue(self):
        lines=['auto37 armed=20 reader=1','hid36 reader=1 qos=0 client_null=0 create_null=0 unopened=0 at=42','goodix: input stop ms=285000 valid=100 bad=0 down=0 move=0 up=0 timeout=0']
        for n in range(3):
            lines.extend([f'auto37 up={n} ms={100+n} count=26','hid36 virtual_failures=0',
                f'hid36 up={26*n+25} virtual=1 samples=26 sum=260 peak=10 late=0 dispatch=1',
                f'hid37 raw={26*n+26} merged=0 wake=0 passed={26*n+26} max=1 late=0 sum=780 peak=10'])
        s='\n'.join(lines)
        self.assertTrue(check(s)['hid_verified'])
        for a,b in [('reader=1','reader=0'),('failures=0','failures=1'),('up=2 ms','up=3 ms'),('passed=78','passed=77'),('down=0','down=1')]:
            self.assertFalse(check(s.replace(a,b))['hid_verified'])
