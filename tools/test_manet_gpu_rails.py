import unittest
from manet_gpu_rails import select_level, rail_tables


class RailTables(unittest.TestCase):
    def test_ceil_not_clamp(self):
        self.assertEqual(select_level([0,16,64,128,192],56),(2,64))
        self.assertEqual(select_level([0,16,64,128,192],192),(4,192))
        with self.assertRaises(ValueError):
            select_level([0,16,64,128],192)

    def test_malformed(self):
        raw = ""
        for i,name in enumerate(("cx.lvl","mx.lvl","mxc.lvl"),1):
            raw+=f"manet-gpu: rail name={name} addr={i:#x} count=3\n"
            for j,v in enumerate([0,16,64]):
                raw+=f"manet-gpu: level name={name} index={j} value={v}\n"
        self.assertEqual(rail_tables(raw*2)["mx.lvl"],[0,16,64])
        for old,new in [("0x2","0x1"),("count=3","count=4"),("value=64","value=16"),
                        ("index=1","index=0"),("value=16","value=96"),("cx.lvl","cx")]:
            with self.assertRaises(ValueError):
                rail_tables(raw.replace(old,new))
