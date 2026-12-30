import unittest

from manet_var53c37z14a_log import frame
from test_manet_var53c37z14_log import TRACE


START = 'manet-z14a: framed=67 bv_before=0 sram=0'
END = ('manet-z14a: br=382 ib=0x61044000 rem=0 roq=0 bv=81 ib=0 rem=0 roq=0 '
       'sram=0x1 bv_fence=5')
DRAW = TRACE.replace('manet-z14: ib=', START + '\nmanet-z14: ib=').replace(
    'manet-z14: retired=', END + '\nmanet-z14: retired=')


class Frame(unittest.TestCase):
    def test_order(self):
        self.assertTrue(frame(DRAW)['verified'])
        self.assertFalse(frame(TRACE)['verified'])
        self.assertFalse(frame(DRAW + DRAW)['verified'])
        self.assertFalse(frame(TRACE + START + '\n' + END)['verified'])
        self.assertFalse(frame(DRAW.replace(END, '') + END)['verified'])

    def test_fences(self):
        for field, bad in [('bv_fence=5', 'bv_fence=4'), ('bv_before=0', 'bv_before=5'),
                           ('framed=67', 'framed=66'), ('br=382', 'br=81'),
                           ('sram=0x1', 'sram=0'), ('actual=5', 'actual=4')]:
            self.assertFalse(frame(DRAW.replace(field, bad))['verified'], field)

    def test_replay(self):
        self.assertTrue(frame(DRAW + '[1.0]: ' + END)['verified'])
        self.assertFalse(frame(DRAW + '[1.0]: ' + END.replace('bv_fence=5', 'bv_fence=0'))['verified'])
