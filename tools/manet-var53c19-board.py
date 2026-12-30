"""Unwind the probe with all driver-owned allocations retained."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
old=Path.home()/'manet-build/var53c18-clean'/d
def edit(name,key,new):
    p=d/name
    assert p.read_bytes()==(old/name).read_bytes(),name
    s=p.read_text()
    assert s.count(key)==1,key
    p.write_text(s.replace(key,key+new))
edit('manet_a750_map.h','manet_resource_probe();','\n\t\tif(manet_pool.visibility==MANET_HOLD)return;')
edit('manet-a750-clock.h','if (active_ok) active_ok=manet_b53_preflight(cc,gmu,smmu);','\n\tif(c19.online)return true;')
edit('manet_a750_xo.h','manet_clock_run(cc,gmu,smmu);','\n\t\tif(c19.online)return;')
edit('manet_a750_cx.h','manet_xo_check(cc);','\n\t\tif(c19.online)return;')
edit('drivers.c','manet_private_map_init();',r'''
    if(c19.online){
        hakios_say("manet-gpu: c19 probe_returned=1 tickets=%u held=%u pool=%u\n",
            c19.done,(unsigned)(manet_pool.visibility==MANET_HOLD),manet_pool.count);
        bool ok=manet_pool.visibility==MANET_HOLD && manet_pool.count==17 && c19_client();
        f5_finish(&c19.device);
        if(!ok)panic("manet-gpu: c19 failure, preserve service until reboot");
        hakios_say("manet-gpu: c19 client_returned=1 done=%u online=%u busy=%u failed=%u\n",
            c19.done,c19.online,c19.busy,c19.failed);
    }''')
