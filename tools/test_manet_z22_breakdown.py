import unittest
from manet_z20_timing import held_breakdown
from manet_z22_stalls import measure

class Breakdown(unittest.TestCase):
    def test_drag_repeats_and_edges(self):
        rows=[dict(end=t,dt=25000,idle=5000,render=18000,after=2000,
                   fence=t in (25000,100000,125000)) for t in range(25000,150000,25000)]
        def window(a,b,n,peak):
            return dict(held=dict(start_us=a,stop_us=b,rate=n*1e6/(b-a),updates=n,peak_gap_us=peak))
        phases={'2':window(20000,125000,2,75000),'4':window(30000,120000,1,70000),
                '6':window(20000,95000,1,70000),'8':window(30000,90000,0,60000)}
        result=measure(dict(rows=rows,phases=phases))
        self.assertEqual(result['2']['parts']['render'],54000)
        self.assertEqual(result['2']['duplicates'],2)
        self.assertEqual(result['2']['first'],5000)
        self.assertEqual(result['2']['render_median'],18000)
        self.assertEqual(result['2']['late'],1)
        self.assertIsNone(result['4']['steady'])
        self.assertIsNone(result['8']['first'])
        self.assertEqual(result['4']['held_start'],0)
        self.assertEqual(result['6']['held_end'],75000)
        self.assertEqual(result['8']['stalls50'],1)
        phases['2']['held']['peak_gap_us']+=1
        with self.assertRaises(ValueError):measure(dict(rows=rows,phases=phases))

    def test_clip(self):
        rows=[dict(end=120,dt=100,idle=31,render=49,after=20),
              dict(end=221,dt=100,idle=39,render=50,after=11)]
        self.assertEqual(held_breakdown(rows,72,203),dict(idle=39,render=71,after=20,rounding=1))
        self.assertEqual(held_breakdown(rows,100,120),dict(idle=0,render=0,after=20,rounding=0))
        self.assertEqual(held_breakdown(rows,121,160),dict(idle=39,render=0,after=0,rounding=0))
    def test_invalid(self):
        r=dict(end=120,dt=100,idle=31,render=49,after=20)
        for bad in [dict(r,end=219),dict(r,end=222),dict(r,end=220,render=50),
                    dict(r,end=220,after=-1,idle=52)]:
            self.assertIsNone(held_breakdown([r,bad],100,194))
