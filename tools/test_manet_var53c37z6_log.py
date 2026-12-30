import unittest
from manet_var53c37z6_log import metal


class Z6(unittest.TestCase):
    def test_triangle(self):
        rows = ['framework=1 create=1','device=1 class=NMV2MetalDevice name=Adreno 750',
                'status=4','triangle red=1152 bad=0']
        s = ''.join('hakios26: manet-z6: '+r+'\n' for r in rows)
        self.assertTrue(metal(s)['triangle_pixels_ok'])
        self.assertFalse(metal(s)['hardware_submission_confirmed'])
        for a,b in [('bad=0','bad=1'),('status=4','status=5'),('1152','1153'),
                    ('NMV2MetalDevice','AGXDevice'),('create=1','create=0')]:
            self.assertFalse(metal(s.replace(a,b))['triangle_pixels_ok'])
        self.assertFalse(metal(s+'manet-z6: skip no-native-device')['triangle_pixels_ok'])

    def test_discovery(self):
        self.assertFalse(metal('')['default_device_reported'])
        d = metal('manet-z6: AGXAccelerator=0\nmanet-z6: framework=1 create=1\nmanet-z6: device=0 class=- name=-')
        self.assertEqual(d['services']['AGXAccelerator'],0)
        self.assertTrue(d['api_available'] and d['default_device_reported'])
        self.assertFalse(d['default_device'] or d['native_device'])

    def test_geometry(self):
        # Independent edge functions for clockwise screen-space triangle.
        vertices = [(64,16),(112,112),(16,112)]
        def inside(x,y):
            return all((b-a)*(y-c) > (d-c)*(x-a)
                       for (a,c),(b,d) in zip(vertices,vertices[1:]+vertices[:1]))
        for y in range(64):
            for x in range(64):
                self.assertEqual(inside(2*x+1,2*y+1), y<56 and 2*abs(2*x-63)<2*y-15)
