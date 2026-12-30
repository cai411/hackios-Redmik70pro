"""Build a diagnostic payload offline, or run it on the connected manet in RAM."""
import argparse
import hashlib
from pathlib import Path
import runpy
import tempfile
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
driver = runpy.run_path(str(ROOT / "tools/var49t-liveact.py"))
ADB = driver["FB"].with_name("adb.exe")
SERIAL = driver["SERIAL"]
PROFILES = {
    "var49u": (95, "keep_words=APContainer,ContainerFetchError,Fatal,appprotection,"
               "MCMUser,personasAreSupported,ramfs:,open,container_query "
               "trace_open=containermanagerd,containermanagerd_system,appprotectiond "
               "trace_open_path=ontainer stacks=liveactivitiesd"),
    "var49u-id": (48, "keep_words=APContainer,ContainerFetchError,appprotectiond[,errtrace:,NOT_CODESIGNED "
                  "errtrace=containermanager:0:170 stacks=liveactivitiesd"),
    "var49v": (320, "keep_words=APContainer,NOT_CODESIGNED,objc-load-test,dlopen_test,OPENED,"
               "dlerror,libobjc-trampolines,appprotectiond],ActivityKit,liveactivitiesd[,ramfs: "
               "trace_open=appprotectiond,dlopen_test trace_open_path=libobjc-trampolines "
               "stacks=liveactivitiesd"),
}
PROFILES["var49v-early"] = (60, PROFILES["var49v"][1])
PROFILES["var49v-mid"] = (165, PROFILES["var49v"][1].replace(
    "stacks=liveactivitiesd", "stacks=SpringBoard"))
PROFILES["var49x"] = (300, (
    "keep_words=APContainer,NOT_CODESIGNED,objc-load-test,dlopen_test,OPENED,"
    "dlerror,libobjc-trampolines,appprotectiond],ActivityKit,liveactivitiesd[,ramfs:"
    "hakios26:,crash,Terminating,NSMotionUsageDescription,TCC "
    "trace_open=appprotectiond,dlopen_test trace_open_path=libobjc-trampolines "
    "stacks=SpringBoard"))
# Same verified var49x image, kernel bytes, filters and diagnostic schedules;
# only the number of secondary cores started changes (four -> two).
PROFILES["var49x-c2"] = PROFILES["var49x"]
PROFILES["var49y"] = (300, PROFILES["var49x"][1].replace(
    "hakios26:,crash,", "hakios26:,surf_test:,crash,"))
# Preserve early surface lifetimes and memory samples before the console
# ring wraps. The loader already retains crashes and hakios26 by prefix.
PROFILES["var49y-probe"] = (210, (
    "keep_words=surf_test,iso-test,MiniIOSurface:,MiniIOMobileFramebuffer:,"
    "memory:,ramfs:,pagein,UPL_,apfs:,VM_FAULT,NSMotionUsageDescription,"
    "NOT_CODESIGNED,display-link,OS_REASON_TCC stacks=SpringBoard"))
PROFILES["var49y-private"] = PROFILES["var49y-probe"]
PROFILES["var49z-private"] = (240, (
    "keep_words=surf_test:,MiniIOSurface:,manet,ramfs:,memory:,MiniIOMobileFramebuffer: "
    "stacks=SpringBoard"))
PROFILES["var49z-early-private"] = (65, PROFILES["var49z-private"][1])
PROFILES["var49z-mid-private"] = (180, PROFILES["var49z-private"][1])
PROFILES["var49z-mid"] = PROFILES["var49z-mid-private"]
PROFILES["var50a"] = (205, PROFILES["var49z-private"][1])
PROFILES["var50a-mid"] = PROFILES["var49z-mid"]
PROFILES["var50a-comm"] = (180, (
    "keep_words=CommCenter[,surf_test:,manet,ramfs:,memory:,ustacks:,MiniIOSurface: "
    "stacks=SpringBoard ustacks=CommCenter ustacks_tname=* ustacks_at=60 "
    "ustacks_ms=30000 ustacks_count=4 ustacks_threads=10"))
PROFILES["var50b"] = PROFILES["var50a-comm"]
PROFILES["var50b-n104"] = PROFILES["var50b"]
PROFILES["var50b-n104-cc"] = (240, (
    "keep_words=errtrace:,ramfs:,memory:,surf_test:,ustacks:,manet "
    "stacks=SpringBoard errtrace=SpringBoard:0:1 ustacks=SpringBoard "
    "ustacks_at=130 ustacks_ms=30000 ustacks_count=4 ustacks_threads=1"))
PROFILES["var50b-n104-mixed"] = (240, PROFILES["var50b-n104-cc"][1] + " ramfs_private_slabs=48")
PROFILES["var51a-panel"] = (600, (
    "keep_words=errtrace:,ramfs:,memory:,surf_test:,ustacks:,manet "
    "stacks=SpringBoard errtrace=SpringBoard:0:1 ustacks=SpringBoard "
    "ustacks_at=100 ustacks_ms=45000 ustacks_count=11 ustacks_threads=1 "
    "ramfs_private_slabs=48 manet_readback=1"))
PROFILES["var51a-zone"] = (600, PROFILES["var51a-panel"][1] + " ramfs_zone_pages=8192")
PROFILES["var51a-demand"] = (600, PROFILES["var51a-panel"][1] + " ramfs_zone_pages=16384")
PROFILES["var51a-demand-early"] = (165, PROFILES["var51a-demand"][1])
PROFILES["var51a-fault"] = (165, PROFILES["var51a-demand-early"][1] + " manet_faults=1")
PROFILES["var51a-alloc"] = (165, PROFILES["var51a-demand-early"][1] + " manet_faults=2")
PROFILES["var51a-transient"] = (165, PROFILES["var51a-alloc"][1] + " manet_apfs_transient=1")
PROFILES["var51a-upl"] = (165, PROFILES["var51a-transient"][1] + " manet_upl_retry=1")
PROFILES["var51a-upl-long"] = (300, PROFILES["var51a-upl"][1])
PROFILES["var51b-scene"] = (300, PROFILES["var51a-upl-long"][1].replace("manet_readback=1", "manet_readback=2"))
PROFILES["var51c-connect"] = PROFILES["var51b-scene"]
PROFILES["var51c-touch-inspect"] = (
    65, PROFILES["var51c-connect"][1].replace("keep_words=", "keep_words=goodix:,") + " touchscreen=-1")
PROFILES["var51c-touch-power"] = (
    65, PROFILES["var51c-touch-inspect"][1].replace("touchscreen=-1", "touchscreen=-2"))
PROFILES["var51c-touch-power2"] = PROFILES["var51c-touch-power"]
PROFILES["var51c-touch-power3"] = PROFILES["var51c-touch-power"]
PROFILES["var51c-touch-power4"] = PROFILES["var51c-touch-power"]
PROFILES["var51c-touch-report"] = (
    75, PROFILES["var51c-touch-inspect"][1].replace("touchscreen=-1", "touchscreen=-3"))
PROFILES["var51c-touch-report1"] = PROFILES["var51c-touch-report"]
PROFILES["var51c-touch-report2"] = PROFILES["var51c-touch-report"]
PROFILES["var51c-touch-report3"] = PROFILES["var51c-touch-report"]
PROFILES["var51c-touch-report4"] = PROFILES["var51c-touch-report"]
PROFILES["var51c-touch-irq"] = (140, PROFILES["var51c-touch-report"][1])
PROFILES["var51c-touch-boardonly"] = (140, PROFILES["var51c-touch-irq"][1] + " manet_touch_only=1")
PROFILES["var51c-touch-queue"] = (140, PROFILES["var51c-touch-boardonly"][1] + " manet_axis_input=1")
PROFILES["var51c-touch-framecompare"] = (140, PROFILES["var51c-touch-boardonly"][1] + " manet_touch_frames=1")
PROFILES["var51c-touch-fullframe"] = (140, PROFILES["var51c-touch-framecompare"][1] + " manet_touch_full=1")
PROFILES["var51c-touch-slices"] = (140, PROFILES["var51c-touch-framecompare"][1] + " manet_touch_full=2")
PROFILES["var51c-touch-axes"] = (140, PROFILES["var51c-touch-framecompare"][1] + " manet_touch_full=3")
PROFILES["var51c-touch-peaks"] = (140, PROFILES["var51c-touch-framecompare"][1] + " manet_touch_full=4")
PROFILES["var51c-touch-track2"] = (140, PROFILES["var51c-touch-framecompare"][1] + " manet_touch_full=5")
PROFILES["var51c-touch-live"] = (
    300, PROFILES["var51c-touch-report"][1].replace("touchscreen=-3", "touchscreen=1"))
PROFILES["var51c-touch-input"] = (
    300, PROFILES["var51c-touch-live"][1].replace("keep_words=", "keep_words=input:,hakios-touch:,") + " manet_axis_input=1")
PROFILES["var51c-touch-delivery"] = (160, PROFILES["var51c-touch-input"][1] + " manet_input_trace=1")
PROFILES["var51d-hid"] = (230, PROFILES["var51c-touch-delivery"][1])
PROFILES["var51d-hid-control"] = (230, PROFILES["var51d-hid"][1].replace("touchscreen=1", "touchscreen=0"))
PROFILES["var51e-hid"] = (230, PROFILES["var51d-hid"][1].replace("keep_words=", "keep_words=IOHID,"))
PROFILES["var51e-reserve"] = (230, PROFILES["var51e-hid"][1] + " manet_reserve=1")
PROFILES["var51e-reserve-long"] = (300, PROFILES["var51e-reserve"][1])
PROFILES["var51e-firstread"] = (230, PROFILES["var51e-reserve"][1]
    .replace("manet_readback=2", "manet_readback=3")
    .replace("ustacks_at=100 ustacks_ms=45000 ustacks_count=11",
             "ustacks_at=30 ustacks_ms=15000 ustacks_count=14"))
PROFILES["var51e-firstread-short"] = (200, PROFILES["var51e-firstread"][1])
PROFILES["var51e-kmem"] = (110, PROFILES["var51e-firstread"][1] + " manet_kmem=1")
# XNU takes a count of 16 KiB pages. Bound the compressor pool at 4 GiB
# to leave more kernel VA for both data ranges without changing physical RAM.
PROFILES["var51e-kmem-cap"] = (110, PROFILES["var51e-kmem"][1] + " vm_compression_limit=262144")
PROFILES["var51e-kmem-cap-long"] = (230, PROFILES["var51e-kmem-cap"][1])
PROFILES["var51g-scene"] = PROFILES["var51e-kmem-cap-long"]
PROFILES["var51h-late"] = (300, PROFILES["var51g-scene"][1])
PROFILES["var51i-input"] = PROFILES["var51h-late"]
PROFILES["var51j-settle"] = PROFILES["var51i-input"]
PROFILES["var52a-clocks"] = (45, PROFILES["var51j-settle"][1] + " manet_gpu=2")
PROFILES["var52b-cx"] = (45, PROFILES["var52a-clocks"][1] + " manet_cx=1")
PROFILES["var52c-xo"] = (45, PROFILES["var52b-cx"][1] + " manet_xo=1")
PROFILES["var52d-sample"] = PROFILES["var52c-xo"]
PROFILES["var52e-ao"] = PROFILES["var52d-sample"]
PROFILES["var52g-map"] = (45, PROFILES["var51j-settle"][1] + " manet_map=1")
PROFILES["var52h-stage"] = PROFILES["var52g-map"]
PROFILES["var52i-tcm"] = (45, PROFILES["var52e-ao"][1] + " manet_tcm_ro=1")
PROFILES["var52j-word"] = (45, PROFILES["var52e-ao"][1] + " manet_tcm_word=1")
PROFILES["var52k-blocks"] = (45, PROFILES["var52e-ao"][1] + " manet_tcm_blocks=1")
PROFILES["var52l-together"] = (45, PROFILES["var52e-ao"][1] + " manet_tcm_all=1")
PROFILES["var52m-smmu"] = (45, PROFILES["var52e-ao"][1] + " manet_map=1")
PROFILES["var52n-cb2"] = (45, PROFILES["var52m-smmu"][1] + " manet_cb2_ro=1")
PROFILES["var52n2-check"] = PROFILES["var52n-cb2"]
PROFILES["var52o-fields"] = PROFILES["var52n2-check"]
PROFILES["var52q-pool"] = PROFILES["var52o-fields"]
PROFILES["var52r-guard"] = PROFILES["var52q-pool"]
PROFILES["var52s-hfi"] = PROFILES["var52r-guard"]
PROFILES["var52t-loop"] = PROFILES["var52s-hfi"]
PROFILES["var52u-gbif"] = PROFILES["var52t-loop"]
PROFILES["var52w-timed"] = PROFILES["var52u-gbif"]
PROFILES["var52y-pll"] = PROFILES["var52w-timed"]
PROFILES["var52z-xo"] = PROFILES["var52y-pll"]
PROFILES["var53a-clock"] = (45, PROFILES["var52z-xo"][1] + " manet_clk_test=1")
PROFILES["var53b1-platform"] = PROFILES["var53a-clock"]
PROFILES["var53b2-platform"] = PROFILES["var53b1-platform"]
PROFILES["var53b3-fault"] = PROFILES["var53b2-platform"]
PROFILES["var53b4-fields"] = PROFILES["var53b3-fault"]
PROFILES["var53b5-format"] = PROFILES["var53b4-fields"]
PROFILES["var53b5a-format"] = PROFILES["var53b5-format"]
PROFILES["var53b5b-restore"] = PROFILES["var53b5a-format"]
PROFILES["var53b5c-disabled"] = PROFILES["var53b5b-restore"]
PROFILES["var53b5d-tcm"] = PROFILES["var53b5c-disabled"]
PROFILES["var53b5e-empty"] = PROFILES["var53b5d-tcm"]
PROFILES["var53b5f-gmu"] = PROFILES["var53b5e-empty"]
PROFILES["var53b5g-start"] = PROFILES["var53b5f-gmu"]
PROFILES["var53b5h-hfi"] = PROFILES["var53b5g-start"]
PROFILES["var53b5i-tables"] = PROFILES["var53b5h-hfi"]
PROFILES["var53b5j-core"] = PROFILES["var53b5i-tables"]
PROFILES["var53b5k-core"] = PROFILES["var53b5j-core"]
PROFILES["var53b5l-snapshot"] = PROFILES["var53b5k-core"]
PROFILES["var53b5m-fixed"] = PROFILES["var53b5l-snapshot"]
PROFILES["var53b5n-sleepdiag"] = PROFILES["var53b5m-fixed"]
PROFILES["var53b5o-clearfirst"] = PROFILES["var53b5n-sleepdiag"]
PROFILES["var53b5p-idlediag"] = PROFILES["var53b5o-clearfirst"]
PROFILES["var53b5q-ifpc"] = PROFILES["var53b5p-idlediag"]
PROFILES["var53b5r-tcsdiag"] = PROFILES["var53b5q-ifpc"]
PROFILES["var53b5s-rscdiag"] = PROFILES["var53b5r-tcsdiag"]
PROFILES["var53b5t-firstboot"] = PROFILES["var53b5s-rscdiag"]
PROFILES["var53b5u-start"] = PROFILES["var53b5t-firstboot"]
PROFILES["var53b5v-gx"] = PROFILES["var53b5u-start"]
PROFILES["var53b5w-oob"] = PROFILES["var53b5v-gx"]
PROFILES["var53b5x-rbbm"] = PROFILES["var53b5w-oob"]
PROFILES["var53b5y-gxmap"] = PROFILES["var53b5x-rbbm"]
PROFILES["var53b5z-gxcheck"] = PROFILES["var53b5y-gxmap"]
PROFILES["var53c-cp"] = PROFILES["var53b5z-gxcheck"]
PROFILES["var53c1-direct"] = PROFILES["var53c-cp"]
PROFILES["var53c2-a2d"] = PROFILES["var53c1-direct"]
PROFILES["var53c3-linear"] = PROFILES["var53c2-a2d"]
PROFILES["var53c4-pixel"] = PROFILES["var53c3-linear"]
PROFILES["var53c5-state"] = PROFILES["var53c4-pixel"]
PROFILES["var53c6-rb"] = PROFILES["var53c5-state"]
PROFILES["var53c6a-ccu"] = PROFILES["var53c6-rb"]
PROFILES["var53c7-clean"] = PROFILES["var53c6a-ccu"]
PROFILES["var53c8-bus"] = PROFILES["var53c7-clean"]
PROFILES["var53c9-cold"] = PROFILES["var53c8-bus"]
PROFILES["var53c9a-zap"] = PROFILES["var53c9-cold"]
PROFILES["var53c10-rect"] = PROFILES["var53c9a-zap"]
PROFILES["var53c11-bgra"] = PROFILES["var53c10-rect"]
PROFILES["var53c12-swap"] = PROFILES["var53c11-bgra"]
PROFILES["var53c13-async"] = PROFILES["var53c12-swap"]
PROFILES["var53c14-ring"] = PROFILES["var53c13-async"]
PROFILES["var53c14a-split"] = PROFILES["var53c14-ring"]
PROFILES["var53c15-sleep"] = PROFILES["var53c14a-split"]
PROFILES["var53c15a-cycle"] = PROFILES["var53c15-sleep"]
PROFILES["var53c16-restart"] = PROFILES["var53c15a-cycle"]
PROFILES["var53c16a-restart"] = PROFILES["var53c16-restart"]
PROFILES["var53c17-stop"] = PROFILES["var53c16a-restart"]
PROFILES["var53c17a-stop"] = PROFILES["var53c17-stop"]
PROFILES["var53c17b-stop"] = PROFILES["var53c17a-stop"]
PROFILES["var53c18-rebind"] = PROFILES["var53c17b-stop"]
PROFILES["var53c19-service"] = PROFILES["var53c18-rebind"]
PROFILES["var53c20-worker"] = PROFILES["var53c19-service"]
PROFILES["var53c21-layer"] = PROFILES["var53c20-worker"]
PROFILES["var53c22-pair"] = PROFILES["var53c21-layer"]
PROFILES["var53c22a-pair"] = PROFILES["var53c22-pair"]
PROFILES["var53c22b-pair"] = PROFILES["var53c22a-pair"]
PROFILES["var53c22c-pair"] = PROFILES["var53c22b-pair"]
PROFILES["var53c22d-pair"] = PROFILES["var53c22c-pair"]
PROFILES["var53c23-reuse"] = PROFILES["var53c22d-pair"]
PROFILES["var53c24-stream"] = PROFILES["var53c23-reuse"]
PROFILES["var53c24a-warm"] = PROFILES["var53c24-stream"]
PROFILES["var53c24b-size"] = PROFILES["var53c24a-warm"]
PROFILES["var53c25-loop"] = (95, PROFILES["var53c24b-size"][1].replace("ustacks_threads=1 ", "ustacks_threads=8 "))
PROFILES["var53c25a-bbd"] = (45, PROFILES["var53c25-loop"][1].replace("ustacks=SpringBoard ustacks_at=30 ustacks_ms=15000 ustacks_count=14 ustacks_threads=8", "ustacks=backboardd ustacks_at=8 ustacks_ms=12000 ustacks_count=3 ustacks_threads=16"))
PROFILES["var53c25b-late"] = (300, PROFILES["var53c25-loop"][1].replace("ustacks_threads=8 ", "ustacks_threads=1 "))
PROFILES["var53c25c-late"] = (300, "keep_words=manet-gpu:,manet-frame:,manet-scene:,manet-connect: " + PROFILES["var53c25b-late"][1].split(" ",1)[1])
PROFILES["var53c26a-fifo"] = PROFILES["var53c25c-late"]
PROFILES["var53c26b-grid"] = PROFILES["var53c26a-fifo"]
PROFILES["var53c27-link"] = (300, PROFILES["var53c26b-grid"][1].replace("manet-frame:,","manet-frame:,manet-c27:,"))
PROFILES["var53c28-scale"] = (300, PROFILES["var53c27-link"][1].replace("manet-c27:,","manet-c27:,manet-c28:,"))
PROFILES["var53c29-tiles"] = (300, PROFILES["var53c28-scale"][1].replace("manet-c28:,","manet-c28:,manet-c29:,"))
PROFILES["var53c29a-band"] = PROFILES["var53c29-tiles"]
PROFILES["var53c30-wide"] = (300,PROFILES["var53c29a-band"][1].replace("manet-c29:","manet-c30:"))
PROFILES["var53c31-reuse"] = PROFILES["var53c30-wide"]
PROFILES["var53c31a-fast"] = PROFILES["var53c31-reuse"]
PROFILES["var53c32-four"] = PROFILES["var53c31a-fast"]
PROFILES["var53c32a-early"] = PROFILES["var53c32-four"]
PROFILES["var53c33-pipe"] = PROFILES["var53c32a-early"]
PROFILES["var53c33a-match"] = PROFILES["var53c33-pipe"]
PROFILES["var53c34-order"] = PROFILES["var53c33a-match"]
PROFILES["var53c34a-chunks"] = PROFILES["var53c34-order"]
PROFILES["var53c35-motion"] = PROFILES["var53c34a-chunks"]
PROFILES["var53c35a-drag"] = PROFILES["var53c35-motion"]
PROFILES["var53c35b-linkdrag"] = PROFILES["var53c35a-drag"]
PROFILES["var53c35c-touch"] = PROFILES["var53c35b-linkdrag"]
PROFILES["var53c36-hid"] = PROFILES["var53c35c-touch"]
PROFILES["var53c36a-reader"] = PROFILES["var53c36-hid"]
PROFILES["var53c37-batch"] = PROFILES["var53c36a-reader"]
PROFILES["var53c37a-gate"] = PROFILES["var53c37-batch"]
PROFILES["var53c37a-auto"] = (300, PROFILES["var53c37a-gate"][1]+" manet_auto=37")
PROFILES["var53c37b-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37c-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37d-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37e-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37f-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37f1-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37g-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37g1-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37h-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37i-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37j-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37j1-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37k3-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37l-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37l1-auto"] = (300, PROFILES["var53c37l-auto"][1]+" caenv=CA_BACKDROP_SCALE=0.5")
PROFILES["var53c37l2-auto"] = PROFILES["var53c37l-auto"]
PROFILES["var53c37l3-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=1")
PROFILES["var53c37l4-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=1 manet_ui_ms=300")
PROFILES["var53c37l5-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=1 manet_ui_ms=1300")
PROFILES["var53c37l7-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=1300")
PROFILES["var53c37m-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300")
PROFILES["var53c37n-auto"] = PROFILES["var53c37m-auto"]
PROFILES["var53c37n2-auto"] = PROFILES["var53c37m-auto"]
PROFILES["var53c37n3-auto"] = PROFILES["var53c37m-auto"]
PROFILES["var53c37o-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=950")
PROFILES["var53c37x2-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37y-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37y1-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37y2-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z1-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z2-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z2a-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z2b-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z3-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z3a-auto"] = PROFILES["var53c37x2-auto"]
PROFILES["var53c37z4-auto"] = PROFILES["var53c37z3a-auto"]
PROFILES["var53c37z4a-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z9-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z9a-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z10-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z11-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z12-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z12a-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z13-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z14-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z14a-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z14at285-auto"] = (285, PROFILES["var53c37z14a-auto"][1])
PROFILES["var53c37z14b-auto"] = PROFILES["var53c37z14at285-auto"]
PROFILES["var53c37z14c-auto"] = PROFILES["var53c37z14at285-auto"]
PROFILES["var53c37z15-auto"] = PROFILES["var53c37z14at285-auto"]
PROFILES["var53c37z15a-auto"] = PROFILES["var53c37z15-auto"]
PROFILES["var53c37z15b-auto"] = PROFILES["var53c37z15a-auto"]
PROFILES["var53c37z16-auto"] = PROFILES["var53c37z15b-auto"]
PROFILES["var53c37z16a-auto"] = (285, PROFILES["var53c37z16-auto"][1]+" caenv=CA_BACKDROP_SCALE=0.25")
PROFILES["var53c37z16b-auto"] = PROFILES["var53c37z16a-auto"]
PROFILES["var53c37z16c-auto"] = PROFILES["var53c37z16b-auto"]
PROFILES["var53c37z16d-auto"] = PROFILES["var53c37z16c-auto"]
PROFILES["var53c37z16e-auto"] = PROFILES["var53c37z16d-auto"]
PROFILES["var53c37z16f-auto"] = PROFILES["var53c37z16e-auto"]
PROFILES["var53c37z16f1-auto"] = PROFILES["var53c37z16f-auto"]
PROFILES["var53c37z17-auto"] = PROFILES["var53c37z16f1-auto"]
PROFILES["var53c37z18-auto"] = PROFILES["var53c37z17-auto"]
PROFILES["var53c37z18t345-auto"] = (345, PROFILES["var53c37z18-auto"][1])
PROFILES["var53c37z19-auto"] = (365, PROFILES["var53c37z18-auto"][1])
PROFILES["var53c37z18a-auto"] = (345, PROFILES["var53c37z18-auto"][1])
PROFILES["var53c37z19a-auto"] = PROFILES["var53c37z18a-auto"]
PROFILES["var53c37z19b-auto"] = PROFILES["var53c37z18a-auto"]
PROFILES["var53c37z20-auto"] = PROFILES["var53c37z18a-auto"]
PROFILES["var53c37z20a-auto"] = PROFILES["var53c37z18a-auto"]
PROFILES["var53c37z20a2-auto"] = PROFILES["var53c37z18a-auto"]
PROFILES["var53c37z20a3-auto"] = PROFILES["var53c37z18a-auto"]
PROFILES["var53c37z20f-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z21a-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z21b-auto"] = PROFILES["var53c37z21a-auto"]
PROFILES["var53c37z22-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z22a-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z22b-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z22c-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z22d-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z23-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z24-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z21-auto"] = PROFILES["var53c37z20f-auto"]
PROFILES["var53c37z20g-auto"] = (PROFILES["var53c37z20f-auto"][0], PROFILES["var53c37z20f-auto"][1]+" ca-free-wakeup=1 vsync=60")
PROFILES["var53c37z20e-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20d-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20c-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20b-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20a9-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20a8-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20a7-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20a6r1-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z20a5-auto"] = PROFILES["var53c37z20a3-auto"]
PROFILES["var53c37z8-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z7-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z6-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z5a-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37z5-auto"] = PROFILES["var53c37z4-auto"]
PROFILES["var53c37x1-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37x-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37w1-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37w-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37v-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37u-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37t1-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37t-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37s-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37s6-auto"] = PROFILES["var53c37s-auto"]
PROFILES["var53c37r1-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=350")
PROFILES["var53c37r-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=950")
PROFILES["var53c37q-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=950")
PROFILES["var53c37p-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=0 manet_ui_ms=2300 fb_up_ms=950")
PROFILES["var53c37o1-auto"] = (300, PROFILES["var53c37o-auto"][1]+" fb_threads=2")
PROFILES["var53c37n4-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=1 manet_ui_ms=2300")
PROFILES["var53c37n1-auto"] = (200, PROFILES["var53c37n-auto"][1])
PROFILES["var53c37l6-auto"] = (300, PROFILES["var53c37l-auto"][1]+" fb_small=1 manet_ui_ms=1300")
PROFILES["var53c37k-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37k1-auto"] = PROFILES["var53c37a-auto"]
PROFILES["var53c37k2-auto"] = (300, PROFILES["var53c37k1-auto"][1]+" park_small=0")
PROFILES["var51f-hid"] = PROFILES["var51e-hid"]
PROFILES["var51f-drag"] = PROFILES["var51f-hid"]
PROFILES["var51c-surf-vmpriv"] = (
    300, PROFILES["var51c-touch-live"][1])
PROFILES["var50b-n104-long"] = (300, (
    "keep_words=surf_test:,manet,ramfs:,memory:,MiniIOMobileFramebuffer:,MiniIOSurface:,ustacks: "
    "stacks=SpringBoard surftrace=160 ustacks=SpringBoard ustacks_at=150 "
    "ustacks_ms=45000 ustacks_count=4 ustacks_threads=1"))
PROFILES["var49x-private"] = PROFILES["var49x"]
PROFILES["var49w"] = (234, (
    "keep_words=APContainer,NOT_CODESIGNED,objc-load-test,dlopen_test,OPENED,"
    "dlerror,libobjc-trampolines,appprotectiond],ActivityKit,liveactivitiesd[,ramfs:"
    "hakios26:,crash,Terminating,NSMotionUsageDescription,TCC "
    "trace_open=appprotectiond,dlopen_test trace_open_path=libobjc-trampolines "
    "stacks=SpringBoard"))


def build(variant):
    seconds, options = PROFILES[variant]
    repack = runpy.run_path(str(ROOT / "tools/repack-payload.py"))
    entries = repack["parse"]((ROOT / "dist/payload-cpu0x4-latediag320.bin").read_bytes())
    before = dict(entries)["cmdline"].rstrip(b"\0").decode()
    if "cpus=4 " not in before or "loader_return_after=320 " not in before:
        raise ValueError("Unexpected base")
    prefix = before.split("keep_words=")[0].replace("loader_return_after=320", f"loader_return_after={seconds}")
    if variant == "var49x-c2":
        if "cpus=4 " not in prefix:
            raise ValueError("Expected four-core base")
        prefix = prefix.replace("cpus=4 ", "cpus=2 ")
        payload = ROOT / "dist/payload-var49x-c2.bin"
    else:
        payload = ROOT / "dist" / f"payload-cpu0x4-{variant}.bin"
    if variant in ("var53c37l2-auto","var53c37n-auto","var53c37n1-auto","var53c37n2-auto","var53c37s6-auto","var53c37z20e-auto","var53c37z20f-auto","var53c37z20g-auto","var53c37z21-auto", "var53c37z21a-auto", "var53c37z21b-auto", "var53c37z22-auto", "var53c37z22a-auto", "var53c37z22b-auto", "var53c37z22c-auto", "var53c37z22d-auto", "var53c37z23-auto", "var53c37z24-auto"):
        if prefix.count("cpus=4 ")!=1:
            raise ValueError("unexpected CPU profile")
        prefix=prefix.replace("cpus=4 ","cpus=6 ")
        payload=ROOT/"dist"/f"payload-cpu0x6-{variant}.bin"
    if variant.endswith("-private"):
        if [n for n, _ in entries].count("kernel") != 1:
            raise ValueError("Expected exactly one development kernel")
        private = runpy.run_path(str(ROOT / "tools/manet_ramfs.py"))["private_slabs"]
        entries = [(n, private(b) if n == "kernel" else b) for n, b in entries]
        print("Private RAMFS kernel", hashlib.sha256(dict(entries)["kernel"]).hexdigest())
    kernels = {
        "var51c-surf-vmpriv": ("xnu27-surf-vmpriv", "d40aaa560db32d6d3e665f488b453afddb12d7a90e8f352dbd0750bd02327020"),
        "var51c-touch-live": ("xnu27-touch-live", "8df59ca22c0f92cbab6fb34f1edb19afdc9e122b733232b2dc1cd6ec6961a78c"),
        "var51c-touch-input": ("xnu27-touch-input", "26096d9c034a4d3a141b57aa0117225196f1312bfdbfce7e3bd0f908bcd8a33b"),
        "var51c-touch-delivery": ("xnu27-touch-delivery", "7efd04d9b857d27353068c9782e2c4ea300a48fc31c7d60b0e2a5fcb3484fd0c"),
        "var51c-touch-irq": ("xnu27-touch-irq", "db6a4195fb119b9cff38df46c85b6d28d1caddb16c2b11016b47de32e0a09bac"),
        "var51c-touch-boardonly": ("xnu27-touch-boardonly", "bbf968cd7e34ff5b3a75c9992a32d59782822ac34a945b0b62f8cfc339b21d96"),
        "var51c-touch-queue": ("xnu27-touch-queue", "7dfa1b07d855f2bc64140a143d73846fe1039cc5eeca3eea9f59c4b126ab94a5"),
        "var51c-touch-framecompare": ("xnu27-touch-framecompare", "b99d6f9cda52438995100338b5da029e278f93d96e77f04dd06d9bf8b8a9b08a"),
        "var51c-touch-fullframe": ("xnu27-touch-fullframe", "e5a4fee9e86e56d636faa6778e7ca599deaa75d3865e570730aa485178b1b778"),
        "var51c-touch-slices": ("xnu27-touch-slices", "506246e94df9598abeebb7a030c2ce54a1b93ab09c79b602f38397320f51d26e"),
        "var51c-touch-axes": ("xnu27-touch-axes", "0aa0786e22f0394a95e02afe4f3dc839be7459f326eeb2789332afe9f67e32f2"),
        "var51c-touch-peaks": ("xnu27-touch-peaks", "6240b7a336a572b99e8708ea9d3c6d2d226a4a14d14ec02bb8531e392fd4971c"),
        "var51c-touch-track2": ("xnu27-touch-track2", "13838d83dcffcdec00a8a7e0e0b51e979bec3ec6c33fed41dd0e00d81ed8ff9a"),
        "var51c-touch-report4": ("xnu27-touch-report4", "f44fd94a982bd346ec74ab842d9a3209a086bfa6b156c1a992fc32e9c3c93e17"),
        "var51c-touch-report3": ("xnu27-touch-report3", "2bb4c2ed5de65c1b610259c066f542acf74ec4d380f19ac85347f85034c45dcb"),
        "var51c-touch-report2": ("xnu27-touch-report2", "46ef0888cde5898d68c87e592b84d2a29feb188821865d8275b4940e2f7ec3ba"),
        "var51c-touch-report1": ("xnu27-touch-report1", "f742542adb4461be2db326295da2b31b592461d85c6816bd27a4398256768dbe"),
        "var51c-touch-power4": ("xnu27-touch-power4", "c98132437ff1d2dacb2c2a3db7e139e75a950586828e197c90ff7a634d20d3c6"),
        "var51c-touch-power3": ("xnu27-touch-power3", "d642213e9fce375c61948732abfa5b05e0b4f1248487d4a35560a931c6ff3832"),
        "var51c-touch-power2": ("xnu27-touch-power2", "0ca86efe0f9cbdeeb5b97905f32315b2d374db4064da2d17d110f208c79c5673"),
        "var51c-touch-report": ("xnu27-touch-report", "c64aec5cd8ea3e91f3e87c9785121cc79b8a27896d914af06974d2b2df4b238e"),
        "var51c-touch-power": ("xnu27-touch-power65", "31e5a1411b66f694a10785b9f43099fb1b7a12ca80caf55ec3b713c21c3e9792"),
        "var51c-touch-inspect": ("xnu27-touch-inspect", "6ef433d0a2b045a5bac76e6bef809451fcf0bde5cf7d3dce080785a80bafc3c7"),
        "var51c-connect": ("xnu27-connect", "a78952f4dca0932adbd65785eba1c4e8a6ff4c2512bf624bdcea84d5e8ac5346"),
        "var51b-scene": ("xnu27-scene", "5d3785d28abfaea689afc3b2d55daa75449c3b975b1b17b7d649c59eb82ae16e"),
        "var51a-upl": ("xnu27-upl", "be38488573ddb0d87be28bdd5bb7c283b89cf83f05619c59c5f0e133fdbcd5a6"),
        "var51a-transient": ("xnu27-transient", "29d3351fd6082ca390419ca9355e2fa54f8be27078245e1bb50bd173130119d3"),
        "var51a-alloc": ("xnu27-alloc", "ad64b0a29db8638a58ffdc86641b47c2b7236de97656c4b46d7618765a63026d"),
        "var51a-fault": ("xnu27-fault", "37ff1fbc420ead67f9e093ca7e59e7378cae2c61ae06f820b192a26cde5b32b0"),
        "var51a-demand": ("xnu27-demand", "77bb1f4db140276fdea3e8192cbb795901a8c05ec4257cf151a291324684cd95"),
        "var51a-zone": ("xnu27-zone", "dee4aa39ef12236bd1f7bb8d0ee996b9ef528af4ef2ab4a8f0deb73c997c8a07"),
        "var51a-panel": ("xnu27-panel", "d32b0a031c6826839fce8be9e2a6a76bdc9603376cba4d104e0c5ae723bc57f3"),
        "var50b-n104-cc": ("xnu27-cctools", "081bcebbfaed70eb7bb62f8279a2ef998b3a75042f927472167ac19b8a8da5ea"),
        "var50b-n104-mixed": ("xnu27-mixed", "dbcda082a9e88704fe23cb55322744e5447729f5790fcdc829a6e0d75f1fd1b4"),
    }
    kernels["var51d-hid"] = kernels["var51c-touch-delivery"]
    kernels["var51d-hid-control"] = kernels["var51d-hid"]
    kernels["var51e-hid"] = kernels["var51d-hid"]
    kernels["var51e-reserve"] = ("xnu27-reserve", "a40eb956444f0da38c69f35405c1df0b8e53f3702c201618df5acdf361c7d112")
    kernels["var51e-reserve-long"] = kernels["var51e-reserve"]
    kernels["var51e-firstread"] = ("xnu27-firstread", "eee088d90e0014c503917c889303c01104a4c68b461a0d95ea14850371ac52b4")
    kernels["var51e-firstread-short"] = kernels["var51e-firstread"]
    kernels["var51e-kmem"] = ("xnu27-kmem", "84bfa50b6ea9e807f90f15c87861a06df535af43375d81457b5ca022fe255cd9")
    kernels["var51e-kmem-cap"] = kernels["var51e-kmem"]
    kernels["var51e-kmem-cap-long"] = kernels["var51e-kmem"]
    kernels["var51g-scene"] = kernels["var51e-kmem"]
    kernels["var51h-late"] = kernels["var51e-kmem"]
    kernels["var51i-input"] = kernels["var51h-late"]
    kernels["var51j-settle"] = kernels["var51i-input"]
    kernels["var52a-clocks"] = ("xnu27-var52a", "c4e11645aa7e5d3e0844de99542f7e6ea8f24bdb2751214eb20323eb14cb7197")
    kernels["var52b-cx"] = ("xnu27-var52b", "18b426ebc419319262081b9e73ca74bb636e4c62b577414c73d789af8fda14a8")
    kernels["var52c-xo"] = ("xnu27-var52c", "6a9667bac24cfa8a10610ce571ae1a06c39ca49560912a71fcb3e67db572aca0")
    kernels["var52d-sample"] = ("xnu27-var52d", "3f2f1a832360d321e6539df15223dcafb0c327ca176a5b0447766b3f074fde14")
    kernels["var52e-ao"] = ("xnu27-var52e", "1c96f89571f1c7c567ed1bc32f1002e8183cd67badab8f60b7178d8891a8043e")
    kernels["var52g-map"] = ("xnu27-var52g", "22d0dcb24d123d765bcff28eee05ce106c9328e568568e7595fcfde56de61b3b")
    kernels["var52h-stage"] = ("xnu27-var52h", "bccd9a955d1e7afeb60c3cb9cca9ac182f68a3a651dffe9e3e50303f5165b33a")
    kernels["var52i-tcm"] = ("xnu27-var52i", "6a17b20475e302cd2fb5be141ab1abfcd5a1f068e3e901a0b4ba963dbf7d02ed")
    kernels["var52j-word"] = ("xnu27-var52j", "3038e8f0b39a79b79287fd3003c269bbe1e3121af8dfd54270dfc5d349c6ba53")
    kernels["var52k-blocks"] = ("xnu27-var52k", "091bf9128629d296601fb4a1cec8c0df9f79a6c41c40538bd92bd14ea7bf5bec")
    kernels["var52l-together"] = ("xnu27-var52l", "232a7af65605eecf0acec27b82142f2b4eefdb1ca7445e4ff2b62c7557dd1e07")
    kernels["var52m-smmu"] = ("xnu27-var52m", "37c3d76d6522992dd85614188d10dd651ac0fc48e3d1dc7276c6076c6d06603c")
    kernels["var52n-cb2"] = ("xnu27-var52n", "d0b73bcf0a44542ffb5c88903f113ad03eb3a96da1ef1238a54fd05007f01e76")
    kernels["var52n2-check"] = ("xnu27-var52n2", "808ea98b0b1b83ad7df4d715690d29be1e37952ccba3950e8c93f3537aa7398a")
    kernels["var52o-fields"] = ("xnu27-var52o", "7af3df7a671ea60e3f48a9cd6d8b37f2d340ef7a85a9febcef16287033e5c928")
    kernels["var52q-pool"] = ("xnu27-var52q", "6991378ae2ae364ed26e3666d5edaad6253d499a3e0c89904f50526c98e1b465")
    kernels["var52r-guard"] = ("xnu27-var52r", "f02c25f5382c6213861fecf4dbc8f130488352448eb5ae1bdc54a034e342ce17")
    kernels["var52s-hfi"] = ("xnu27-var52s", "502e7df2aed7f323c4e534040f45b0de3b38dfb1c036fa8df5bf232ecb1712bb")
    kernels["var52t-loop"] = ("xnu27-var52t", "090e429c25a7b8187896d80de3428431660c4b19945023151420759daad32853")
    kernels["var52u-gbif"] = ("xnu27-var52u", "784aeced576feee3a5460403952d564aba510ed4a9e2c3f7252a48893b8eb6b1")
    kernels["var52w-timed"] = ("xnu27-var52w", "ca0b7d0ede9380aa5d56654ad9627c81ed83132123ce328f2760d17c740e94ae")
    kernels["var52y-pll"] = ("xnu27-var52y", "a9f82a14733cfa8c55536dfafaa40baf5fb1d8430beb4be462027e952ee1f032")
    kernels["var52z-xo"] = ("xnu27-var52z", "5dd77fd483218d2a3ad5f5aa901a1d7c23ce581a57300d66c5a3f79309f3aa88")
    kernels["var53a-clock"] = ("xnu27-var53a", "af7a662b6dae30d0b8a28e37feb58c8b94b3b685bf7194070c8f6c44b319b18b")
    kernels["var53b1-platform"] = ("xnu27-var53b1", "343e58161dc00cda91f7678f018f5729e9c5439834e1bc2b8d1b73ce15e0e857")
    kernels["var53b2-platform"] = ("xnu27-var53b2", "527d1d942fc89693075c584ffec234b5218e8da3e5bb853965eeab4b2c171ee0")
    kernels["var53b3-fault"] = ("xnu27-var53b3", "4bca6a89e8439b07d0b4669077312cb0bd76677f4f8c14985c728cc8e3b9bd22")
    kernels["var53b4-fields"] = ("xnu27-var53b4", "6018f15e99ce914d0788561fcc894f0a7d4771633c8b8c4e215d77914cd0faba")
    kernels["var53b5-format"] = ("xnu27-var53b5", "ec00ed97905e567a8dd58eb579ed8986bc63ad58d3b02af2784b7097448f0007")
    kernels["var53b5a-format"] = ("xnu27-var53b5a", "d2d16ec0b363e01d8396f186afdc9de4b2dc5f43ff84533c1f7f77fcc75ffaad")
    kernels["var53b5b-restore"] = ("xnu27-var53b5b", "3e015141f77650835bee327a4e4cded43da8534ba54d9a6acf53a356f7eba377")
    kernels["var53b5c-disabled"] = ("xnu27-var53b5c", "f71bca8f787d83eb3f1b31dcba11f32d42e4f56762b8c1309484d9fb28b030ed")
    kernels["var53b5d-tcm"] = ("xnu27-var53b5d", "d2fa8e4899de77ee89af412f3194350e46dd693461a9e5e076ca20ae9ba73db9")
    kernels["var53b5e-empty"] = ("xnu27-var53b5e", "59e7231ea35a289e4676798448d42dea7711bc874fe757d070228d49d438b975")
    kernels["var53b5f-gmu"] = ("xnu27-var53b5f", "2814354bf8150812e007ef66a80dc474c4761a7747bd57524c92a996cfd7b9a9")
    kernels["var53b5g-start"] = ("xnu27-var53b5g", "848546f06d21314c33fc146d8e4c7dcf193632c477fa43e3e9d62bc1a5439964")
    kernels["var53b5h-hfi"] = ("xnu27-var53b5h", "e44b41d2b5a7bf83c01f2718b7ad1970b2c356688cb1d3f0a21d06fb9648efef")
    kernels["var53b5i-tables"] = ("xnu27-var53b5i", "23d31cc3a64f969b462a106f53aac0b1e203cc6719385f281472472a1652b9e0")
    kernels["var53b5j-core"] = ("xnu27-var53b5j", "a4b292c60ebfcb4bb756c2769ec8b0dfb907d5ac88b3a19ec04341d787027887")
    kernels["var53b5k-core"] = ("xnu27-var53b5k", "772fa78c16b47d72792fc13d491942f322a55e9d4c582053172aded6420fa60e")
    kernels["var53b5l-snapshot"] = ("xnu27-var53b5l", "f15ccbe4de0eff2a7b1d6206c4753db51c613311895080d6259d7bc0438dd3a8")
    kernels["var53b5m-fixed"] = ("xnu27-var53b5m", "fb824cc2a5c776ece333b5bf7269d1d593dae691167a36686739697ae32368b5")
    kernels["var53b5n-sleepdiag"] = ("xnu27-var53b5n", "e857979ac94aa52e6019f1bebb3dcb650b8588b8ab0668b6496915c8c08c271f")
    kernels["var53b5o-clearfirst"] = ("xnu27-var53b5o", "dae6768bb331d180d0fb5205d8f3b9ee1a873b41f48cab47962439c57fe68a36")
    kernels["var53b5p-idlediag"] = ("xnu27-var53b5p", "dfbc9264e939ca88831d25128a69d8ab24ed1effc920df284f383f7679139dcb")
    kernels["var53b5q-ifpc"] = ("xnu27-var53b5q", "827f8e6c281492bcfc1916f008c5d1c4b64a49f2a700f16954c7034baf63af34")
    kernels["var53b5r-tcsdiag"] = ("xnu27-var53b5r", "fc6faaa91d3516fac287dd3e2a8bfb5a989ae85b3df22459ab51197e1df5b998")
    kernels["var53b5s-rscdiag"] = ("xnu27-var53b5s", "5c3b36113c56c2a7ed7bd9124cedf403df1816708742df7db4a663674019ef61")
    kernels["var53b5t-firstboot"] = ("xnu27-var53b5t", "92c51522e5ccaaf0672714ad8eade500a3dea3705e763ad92cf1c368fab72d35")
    kernels["var53b5u-start"] = ("xnu27-var53b5u", "7c6571926339a2a411afea8ab59a2fd8fff77a6ae16f08bb76b4ffe5b7fd7f69")
    kernels["var53b5v-gx"] = ("xnu27-var53b5v", "7e3e876f0766ed8e18de7bc5184023b0abe0253e4dad59bb47b4a377158936e7")
    kernels["var53b5w-oob"] = ("xnu27-var53b5w", "ff4e2d66ddd65e711b61e723a7859b003dda3c3fee392e6a6d00ab96618eb36a")
    kernels["var53b5x-rbbm"] = ("xnu27-var53b5x", "7a2b45717f457139a049210374c99d65c3ef02106f389f3c6e177958ec749936")
    kernels["var53b5y-gxmap"] = ("xnu27-var53b5y", "d5a6c7a24d65fab2f476f936c8c3b8d86bef925b7ffec5713a66c85467ac9f74")
    kernels["var53b5z-gxcheck"] = ("xnu27-var53b5z", "d060ca65193f9f4feb6e053793a2fe6f55c3824763f934f66f5a492a09242df0")
    kernels["var53c-cp"] = ("xnu27-var53c", "71f3a658d6804e1a4c399f0f831102f220eb42097d3bf5eea52ad1f4e9470b99")
    kernels["var53c1-direct"] = ("xnu27-var53c1", "70ef37beb413daa94d7239aa8f409114c7d958a03b349c29ec1c63d046d73c9d")
    kernels["var53c2-a2d"] = ("xnu27-var53c2", "9c268bf10fa260f700cf875bc9e8d3c8f98b8f95afc522d4dcb590e0a464c681")
    kernels["var53c3-linear"] = ("xnu27-var53c3", "8b9b7b2e83621192d076758295ea7410599c20409814d89bf22fab23bea89445")
    kernels["var53c4-pixel"] = ("xnu27-var53c4", "c9685b90b75a1ac4164c0922493b97ec5bec37ca75735e3213e7ad3a5d2e8eaa")
    kernels["var53c5-state"] = ("xnu27-var53c5", "91873af666a58b5464ae3b565cf99e63c511828799f3e74db16a1588817bd0cf")
    kernels["var53c6-rb"] = ("xnu27-var53c6", "9e6836f63e565bb029a88b8c11882998b79915943e9bfbf99c063bd48da14f03")
    kernels["var53c6a-ccu"] = ("xnu27-var53c6a", "d28c9a4cbe6468cbf7f3104e05551c6417d5b8603727cc581aa4f1c78765e2f9")
    kernels["var53c7-clean"] = ("xnu27-var53c7", "c8dfc28497c6ca62878408310732870b6dbdff36acfff254e2aa647a3959f621")
    kernels["var53c8-bus"] = ("xnu27-var53c8", "002c25acd3311d960c77e49ec5b585d33b6a43f4a6cf7c7b5c53bec64a2d4511")
    kernels["var53c9-cold"] = ("xnu27-var53c9", "0c1ce111c26a3cc3dbd021a5956da38ba5e0f29ffbd769fa35f2a6cc98934fa1")
    kernels["var53c9a-zap"] = ("xnu27-var53c9a", "2cf0704f64a2463f6109f5d184431b4def61517782f8e8405ceda7fbb6ef11eb")
    kernels["var53c10-rect"] = ("xnu27-var53c10", "4f0ca30335927f46274d11e5ff5dbfbb40564b4e0456dbdaaf6609d2eb93f3f1")
    kernels["var53c11-bgra"] = ("xnu27-var53c11", "5f17321fa76749e8f4ef5d0416f4ce5c3f4f11f156d0ee047defb50cd8f20b59")
    kernels["var53c12-swap"] = ("xnu27-var53c12", "60854d7afd88bb6bf197bb22c1e826e9f615d5706c22663543d157eb25282319")
    kernels["var53c13-async"] = ("xnu27-var53c13", "5c02ccd8c718edf38e405c62d83ca3a15b73ee2804dfc38712a554ef18bbbde8")
    kernels["var53c14-ring"] = ("xnu27-var53c14", "58f5fe5a9b477d48cb4bf1ea42b0e28eb466091587c37e4f4065c9d640a11ff2")
    kernels["var53c14a-split"] = ("xnu27-var53c14a", "de24c0cc879b23cc12bddb4dd9f287055d2ebe1154d45d90c2dfd28b19c6040a")
    kernels["var53c15-sleep"] = ("xnu27-var53c15", "394598d94da463177eaef9b8f7d82db6ac8b2dd04ae7ace05f3746fe45ea7c86")
    kernels["var53c15a-cycle"] = ("xnu27-var53c15a", "1fec9b51faa6fb469f9c6cac7da0bcb82d0d6458ce91faf764f93e4caefc9784")
    kernels["var53c16-restart"] = ("xnu27-var53c16", "0bdab03dc6d1c56cff4e938318216364b02b1399392be4e49c7a4f7cbb0eb40a")
    kernels["var53c16a-restart"] = ("xnu27-var53c16a", "95239d0c9c84bef2d0a5a3990a587482072c4958917be5191f39fbbf9152dca8")
    kernels["var53c17-stop"] = ("xnu27-var53c17", "5794a04bf352a094529c43505fcd4d0014abe6f828c8edc1f4f8bbdb1214be28")
    kernels["var53c17a-stop"] = ("xnu27-var53c17a", "6a41a0394f1cf4470367e2435d7260710e993d9c59143f09e917eda6d178dec7")
    kernels["var53c17b-stop"] = ("xnu27-var53c17b", "a113e73cbf9e6ea68e8660ca1881f2f9691b2781cb7b3a22195317bb0d6c5999")
    kernels["var53c18-rebind"] = ("xnu27-var53c18", "1c1cf5e904737fea3ae50656c524a2f3162241ff56ad280b5250636f514eca06")
    kernels["var53c19-service"] = ("xnu27-var53c19", "cd0bd3613f7f016375e64b7f56cda946c84aff7dae70ccbbdbf11a3294c5c5ea")
    kernels["var53c20-worker"] = ("xnu27-var53c20", "98cdc10aad4b20b33bb03972dc9d4912ac34b170cccb29be6b2e4069254188dc")
    kernels["var53c21-layer"] = ("xnu27-var53c21", "b355c524a49d6b74d860b17349a1aea2388cfbf61c76bb3334df0171d20fa98b")
    kernels["var53c22-pair"] = ("xnu27-var53c22", "dca4d5fa7e3e954515a75dc67cd37f3275556f62f0c0510b2f4a9b330ad1c227")
    kernels["var53c22a-pair"] = ("xnu27-var53c22a", "e1853a56a54b1cdfa85576e04b128e7f20a926b281139a1bbbee69702fc68258")
    kernels["var53c22b-pair"] = ("xnu27-var53c22b", "4e5c538d63b278d45a47733c901e6b6363b2650bab85166adb0e36d2d7ecd742")
    kernels["var53c22c-pair"] = ("xnu27-var53c22c", "49c81ac28f0fc2ee8bb2c8732ae440cb272c7c7beb623c1e05183b981df6a6e4")
    kernels["var53c22d-pair"] = ("xnu27-var53c22d", "9dc30b83bee493b820144f6d3d99451625b133be800f12458be9ce7c99599757")
    kernels["var53c23-reuse"] = ("xnu27-var53c23", "fed41c26a95f0e61f5bfac7c55769ab65b94484b673352746db19d7e2fccfce3")
    kernels["var53c24-stream"] = ("xnu27-var53c24", "58940e15ad696d5e598d40c3816a60bf997ea1686a01d983894b29f48c9c999e")
    kernels["var53c24a-warm"] = ("xnu27-var53c24a", "94bfae2f55c8da1fb39fa47e02023a125e548205a2bbda3b30a2d9e42ccf4900")
    kernels["var53c24b-size"] = ("xnu27-var53c24b", "e45850e0a6fa1d577c2e4b743bbd1892341926030e84f44a1867572e77c7ee9b")
    kernels["var53c25-loop"] = ("xnu27-var53c25", "31760e4bc60b313470b1c4365fd6897875eab0934c921652c0d4b58ed41b4660")
    kernels["var53c25a-bbd"] = kernels["var53c25-loop"]
    kernels["var53c25b-late"] = ("xnu27-var53c25b", "a6842ce2f973b616f3c534afb7431ca1f7ce3f2ceaaea5e74aa1b7cc7d1d0774")
    kernels["var53c25c-late"] = ("xnu27-var53c25c", "c8bc12293ac44f8052117c8f68c5c82d974e370f45e919e3c81fd731dda3e7e7")
    kernels["var53c26a-fifo"] = ("xnu27-var53c26a", "36b101849daf2746d8082858d8cc15cf2e2707f887d1c2ad963d34925072614c")
    kernels["var53c26b-grid"] = ("xnu27-var53c26b", "fe1c7b19f21280699c92f27cd2130a284c55233ac351492a88aebb40cb7fcc19")
    kernels["var53c27-link"] = ("xnu27-var53c27", "e1eed3225959b7b45488e85a670e439974e78649fe9202358396b6dd62d2865e")
    kernels["var53c28-scale"] = ("xnu27-var53c28", "5f09ae3720ec8cdea8741c335d3a9483e2b43bc43f0d5007a8952d55650505dc")
    kernels["var53c29-tiles"] = ("xnu27-var53c29", "8be25e6099e936c77ab0c94603979e9b47a3c6e5c7140f09e41df59bff099db2")
    kernels["var53c29a-band"] = ("xnu27-var53c29a", "3c45e3ea4dfba3aea3891ba1016ea0e34434f6c71466e1bca5421770d1a0bebb")
    kernels["var53c30-wide"] = ("xnu27-var53c30", "32021121a7f54d340eaef039d0256e897d85107d631a0b8c8c8e524012632ad4")
    kernels["var53c31-reuse"] = ("xnu27-var53c31", "5fbeed0eda549f9266bbfdaf26293484ea0b18cdb71193c4a58fa4a55f22e8a5")
    kernels["var53c31a-fast"] = ("xnu27-var53c31a", "06d755baf5c83e80f76e61963f55e0949146b20f09fbc7cb40291a2abad3766c")
    kernels["var53c32-four"] = ("xnu27-var53c32", "d9f2431982fa7331e6f844a37e83f31f1e6c561938b175b3b65dc1fd54498fc7")
    kernels["var53c32a-early"] = ("xnu27-var53c32a", "b03e94ea42cb1c3f170efaed9ff1741a92d1a4c378457c665cdee2700fb131d7")
    kernels["var53c33-pipe"] = ("xnu27-var53c33", "d8bd52d04440fa0a99d168203018567ec880c1e5d82cb29c5df71cce1942916f")
    kernels["var53c33a-match"] = ("xnu27-var53c33a", "41f53a47dda8a22c49f86ebeb11cf35df4a09aa73737d2758a282e432130ff64")
    kernels["var53c34-order"] = ("xnu27-var53c34", "4e08d9c36657ac4ef918df1e5004d513b53564ab5484af268c53bbe3f810e8d3")
    kernels["var53c34a-chunks"] = ("xnu27-var53c34a", "87bbe9f775a70076dc818cb49b13807bcbc4e03ffd0094bc3d760b76eda11b33")
    kernels["var53c35-motion"] = ("xnu27-var53c35", "42f66f8e8366ea616560769e6be76e947c4448e731b9e0c0867d83f7199db03d")
    kernels["var53c35a-drag"] = ("xnu27-var53c35a", "01d65531d063046e2b15f1f59636240aa02c318ae81c70c5e72124322e45e19c")
    kernels["var53c35b-linkdrag"] = ("xnu27-var53c35b", "5b8c3e486cea86f5949e7efaed42d963f5fbb01d3181ff7f9815c8f17f7e60cb")
    kernels["var53c35c-touch"] = ("xnu27-var53c35c", "75e8e065fa999418af6d3dcdd6223f68bc92f86d177f480ddf6062185625a10b")
    kernels["var53c36-hid"] = kernels["var53c35c-touch"]
    kernels["var53c36a-reader"] = kernels["var53c36-hid"]
    kernels["var53c37-batch"] = ("xnu27-var53c37", "9fe8c0db501ce6852d1933127ed3fee8de927b99e46e3a6e8419558ffe5114ca")
    kernels["var53c37a-gate"] = kernels["var53c36a-reader"]
    kernels["var53c37a-auto"] = ("xnu27-var53c37auto", "7767e8c0a419147eddd41ee3b641bbcd73bc7bd0c15ae0d8cef6419685c2c491")
    kernels["var53c37b-auto"] = kernels["var53c37a-auto"]
    kernels["var53c37c-auto"] = kernels["var53c37a-auto"]
    kernels["var53c37d-auto"] = kernels["var53c37a-auto"]
    kernels["var53c37e-auto"] = ("xnu27-var53c37e", "2f15b07d72a0cc62cb5d920fc2e45ec283dee3ea08145c5206bb07da5acebb39")
    kernels["var53c37f-auto"] = ("xnu27-var53c37e", "2f15b07d72a0cc62cb5d920fc2e45ec283dee3ea08145c5206bb07da5acebb39")
    kernels["var53c37f1-auto"] = ("xnu27-var53c37f1", "50236a1e4b2117432125df56a4169e2e970b5f585c223811ac294012ed7d86dd")
    kernels["var53c37g-auto"] = ("xnu27-var53c37g", "013b2fa8f4a39ea1e018cd871ac9d7d00093393faabb6ceaee080e9465213fe1")
    kernels["var53c37g1-auto"] = ("xnu27-var53c37g", "013b2fa8f4a39ea1e018cd871ac9d7d00093393faabb6ceaee080e9465213fe1")
    kernels["var53c37h-auto"] = ("xnu27-var53c37g", "013b2fa8f4a39ea1e018cd871ac9d7d00093393faabb6ceaee080e9465213fe1")
    kernels["var53c37i-auto"] = ("xnu27-var53c37g", "013b2fa8f4a39ea1e018cd871ac9d7d00093393faabb6ceaee080e9465213fe1")
    kernels["var53c37j-auto"] = ("xnu27-var53c37j", "eab9ba2b9986cae4eb5012781626fb8f963548c989fce4d45ce42647b0d59363")
    kernels["var53c37j1-auto"] = ("xnu27-var53c37j", "eab9ba2b9986cae4eb5012781626fb8f963548c989fce4d45ce42647b0d59363")
    kernels["var53c37k3-auto"] = ("xnu27-var53c37k3", "65d32ceee596b8d48f23d8b5e2d63f6368f0da8f1c3fda6f7ee83a58ccc56f97")
    kernels["var53c37l-auto"] = ("xnu27-var53c37l", "6bcba69554a812242acdae45a827b1fda9ba2dcfbb4e892481f06d1936c5207d")
    kernels["var53c37l1-auto"] = kernels["var53c37l-auto"]
    kernels["var53c37l2-auto"] = kernels["var53c37l-auto"]
    kernels["var53c37l3-auto"] = kernels["var53c37l-auto"]
    kernels["var53c37l4-auto"] = ("xnu27-var53c37l4", "657f889f4a4f48cbd6c1385be5b6b0d89f5441366e5fe6f0773ef9e7aa20c88e")
    kernels["var53c37l5-auto"] = ("xnu27-var53c37l5", "8e4d40f546ef18513cc9314191c0eb6095fc4d0bb7636cb740a0b0c261469bf6")
    kernels["var53c37l7-auto"] = ("xnu27-var53c37l5", "8e4d40f546ef18513cc9314191c0eb6095fc4d0bb7636cb740a0b0c261469bf6")
    kernels["var53c37m-auto"] = ("xnu27-var53c37m", "7992d7d84159b1314b062f80628b6f59c5652a9d00d1b5f4340718c1350b8186")
    kernels["var53c37n-auto"] = ("xnu27-var53c37n", "202143f6dc199467c6102dd998623e4251f93c26b1094234cd8857bc16337926")
    kernels["var53c37n2-auto"] = ("xnu27-var53c37n2", "df1bc3cf55e3334921997b618721d55a2804cb5787602412494aa10a61ac6c54")
    kernels["var53c37n3-auto"] = kernels["var53c37n-auto"]
    kernels["var53c37o-auto"] = ("xnu27-var53c37o", "1d9f654bc5a640f0b45712574b047c52f868954d11d05af35e2f2fa1f2dff1c4")
    kernels["var53c37x2-auto"] = ("xnu27-var53c37x2", "068f8b25783d3376a9848a986971fdf0689c67c450d14ef36f21f73d0a768465")
    kernels["var53c37y-auto"] = kernels["var53c37x2-auto"]
    kernels["var53c37y1-auto"] = kernels["var53c37x2-auto"]
    kernels["var53c37y2-auto"] = kernels["var53c37x2-auto"]
    kernels["var53c37z-auto"] = ("xnu27-var53c37z", "43d6cf9eac7012e94255282333e7e8269f2d5cc9c268e504071338d435c1d92b")
    kernels["var53c37z1-auto"] = ("xnu27-var53c37z", "43d6cf9eac7012e94255282333e7e8269f2d5cc9c268e504071338d435c1d92b")
    kernels["var53c37z2-auto"] = ("xnu27-var53c37z2", "7b9856cad1cbf23ec464348b5648226c5e4c22b31854e3358523a4275aa3b6f6")
    kernels["var53c37z2a-auto"] = ("xnu27-var53c37z2", "7b9856cad1cbf23ec464348b5648226c5e4c22b31854e3358523a4275aa3b6f6")
    kernels["var53c37z2b-auto"] = ("xnu27-var53c37z2", "7b9856cad1cbf23ec464348b5648226c5e4c22b31854e3358523a4275aa3b6f6")
    kernels["var53c37z3-auto"] = ("xnu27-var53c37z3", "2521f41d5bd755e3da0f5c1e5c3402c14e4a618361e9035a75deb67518339c7f")
    kernels["var53c37z3a-auto"] = ("xnu27-var53c37z3a", "fa1d01642d2904cf45c9a0992dcc63d303be7754f5e798418583e0904fad0c4f")
    kernels["var53c37z4-auto"] = ("xnu27-var53c37z4", "fe040f883f65be787ea18dbf48eff075436a2beab8e8112de4063839fa7f2f2b")
    kernels["var53c37z4a-auto"] = ("xnu27-var53c37z4a", "60ab75e5bd86ed18c81213824343576719302d11723b312e39f5c0d3a4efb294")
    kernels["var53c37z5a-auto"] = ("xnu27-var53c37z5a", "4f44411b8ae60d423d1002d4d4e3bf012fb450e03fce437e5beb4f3a15d8459e")
    kernels["var53c37z8-auto"] = ("xnu27-var53c37z8", "f0ff82798505f6e2df75c58428e492f60b2f3c9786ce1b4fd8beb85a6d57022c")
    kernels["var53c37z9-auto"] = kernels["var53c37z8-auto"]
    kernels["var53c37z9a-auto"] = kernels["var53c37z8-auto"]
    kernels["var53c37z10-auto"] = ("xnu27-var53c37z10", "6f2bfc4aec6a573425e25ccd0a33eabe0d5886e8574afbbb95c34c713fc4a479")
    kernels["var53c37z11-auto"] = ("xnu27-var53c37z11", "8ea20d6ec1505455156f967d223644afba203e2287d229f81029fd04ff672d96")
    kernels["var53c37z12-auto"] = ("xnu27-var53c37z12", "8159a227e907c8a564957a5a338c681d9bf1adcc890afbec67cad015ee38798b")
    kernels["var53c37z12a-auto"] = ("xnu27-var53c37z12a", "65a97f71e6246b005d12fb10b28012ae43c428d77422bf74c0282dc2f140b7f1")
    kernels["var53c37z13-auto"] = kernels["var53c37z12a-auto"]
    kernels["var53c37z14-auto"] = ("xnu27-var53c37z14", "7c478c49bddeb28828e218ade23b6b41e317403f627a74ad6c0ed60809b43413")
    kernels["var53c37z14a-auto"] = ("xnu27-var53c37z14a", "9004d50f69d86019b1b273fa73052b4d6591e678e667446cecd015aa9cbe24bb")
    kernels["var53c37z14at285-auto"] = kernels["var53c37z14a-auto"]
    kernels["var53c37z14b-auto"] = ("xnu27-var53c37z14b", "bdc27958e85935c658c758a18296684fad585b6c1fade9c1f8d8fa9d14804b19")
    kernels["var53c37z14c-auto"] = ("xnu27-var53c37z14c", "2dd756ba8e2dec25cee9532fae485fb86a24a29ea372df71c09df66a3422b28f")
    kernels["var53c37z15-auto"] = ("xnu27-var53c37z15", "67bd18f6f9993f2066f448d12d4af64076b61d158f19298f064db05f6fd37832")
    kernels["var53c37z15a-auto"] = ("xnu27-var53c37z15a", "25bbfe3c21b30953244840a3df2220c3fabda54641e161d472cf0030f3340eb1")
    kernels["var53c37z15b-auto"] = ("xnu27-var53c37z15b", "af40c8e3990816185b90b672af8e70139f1270c17d2e4ca7e1079e616d416a94")
    kernels["var53c37z16-auto"] = ("xnu27-var53c37z16", "bfe0cf0a1b6d25b41b2ff69af5a0e29e385d731537e1679036e961b6e4cfab7f")
    kernels["var53c37z16a-auto"] = kernels["var53c37z16-auto"]
    kernels["var53c37z16b-auto"] = ("xnu27-var53c37z16b", "67a92c751b2b58f6737108c1d4562dd085d05311f69ce79d34284ab490c033f7")
    kernels["var53c37z16c-auto"] = kernels["var53c37z16b-auto"]
    kernels["var53c37z16d-auto"] = ("xnu27-var53c37z16d", "15d125c721273c725c779f9ffb53805786ad5b83b0d0ca46717a30b3f728fa95")
    kernels["var53c37z16e-auto"] = ("xnu27-var53c37z16e", "5a2f070aef5053716c0ee5388cbe7d57680ef3d0d8b05a028a249fca6b7d8eba")
    kernels["var53c37z16f-auto"] = kernels["var53c37z16e-auto"]
    kernels["var53c37z16f1-auto"] = kernels["var53c37z16f-auto"]
    kernels["var53c37z17-auto"] = kernels["var53c37z16f1-auto"]
    kernels["var53c37z18-auto"] = ("xnu27-var53c37z18", "2b8ea39de39482f0a708df1ec10d1cb165f1e2659e5fcc3c8a7b7cf31f21336e")
    kernels["var53c37z7-auto"] = ("xnu27-var53c37z7", "0518f46f2a2a651800f17fa7f788d6b964a0b169e692876afcf016d15d08d9b6")
    kernels["var53c37z6-auto"] = kernels["var53c37z5a-auto"]
    kernels["var53c37z5-auto"] = ("xnu27-var53c37z5", "857c66363725d4bd01047b98f7b7e481963b8851670fde6c13dbbd10a4c13b48")
    kernels["var53c37x1-auto"] = ("xnu27-var53c37x1", "01c2462423e4fe6934692ace8b852719769ee54780854ae9c4bab93a267d6a72")
    kernels["var53c37x-auto"] = ("xnu27-var53c37x", "530611f02ad6e09f22a92712f1204160a04e0df41685cac5dcb5b52100d24b61")
    kernels["var53c37w1-auto"] = ("xnu27-var53c37w1", "00f7724d2acd7a7708d5b2e69d92c77732b0b51b57db8d404fec791f7a18f094")
    kernels["var53c37w-auto"] = ("xnu27-var53c37w", "37692067fb293a6d8f28a656b79b82c6570d011883438c97b9e47e3272afebe8")
    kernels["var53c37v-auto"] = ("xnu27-var53c37v", "d7d2760e6e60755f399f9818b80656878dbcc62d5ad9ce5768a0e54e595239ba")
    kernels["var53c37u-auto"] = ("xnu27-var53c37u", "ff7c96cd420fd956406da0ac9eb02f3f182cd2824625b1df1afcd92aae6065e9")
    kernels["var53c37t1-auto"] = ("xnu27-var53c37t1", "c03056a2a60e69c76b02a635d0c22d9992b6018143f81a00115300f695a54d12")
    kernels["var53c37t-auto"] = ("xnu27-var53c37t", "3af87a6a34c87093fe756711b27d222fb05bf884fc01c356f67d20249520abfa")
    kernels["var53c37s-auto"] = ("xnu27-var53c37s", "56668a4b531445a91b27a8031392ca64df0c4dda62b7504bf5c386f3aa12d213")
    kernels["var53c37s6-auto"] = kernels["var53c37s-auto"]
    kernels["var53c37r1-auto"] = ("xnu27-var53c37r1", "a63aa814e3ccaf481849d50f61389964f28ac8d57cca55d8af0301ff478ac55e")
    kernels["var53c37r-auto"] = ("xnu27-var53c37r", "738c70066eead2b2cf25f0e864787cc60422953313c042177fb1fa4efd295c70")
    kernels["var53c37q-auto"] = ("xnu27-var53c37q", "47676515df7ab488f1eebc49bfbe4aabf2ac29ef589ba71700e95d2b5d38c369")
    kernels["var53c37p-auto"] = ("xnu27-var53c37p", "8418da1b25be673ef1cad4c744e6e24a0da8c9c8351400dff5a509bcbffb7cc7")
    kernels["var53c37o1-auto"] = kernels["var53c37o-auto"]
    kernels["var53c37n4-auto"] = kernels["var53c37n-auto"]
    kernels["var53c37n1-auto"] = kernels["var53c37n-auto"]
    kernels["var53c37l6-auto"] = ("xnu27-var53c37l6", "683d0b48456e0c1f36c22ec3995209783934532092c97776e8897cf9b54cc17f")
    kernels["var53c37k-auto"] = ("xnu27-var53c37k", "0e3e2c04425b8d24bd63975fec41d35b2a1c2289708594c6bf78807b8a4bcc40")
    kernels["var53c37k1-auto"] = ("xnu27-var53c37k1", "7c6d4eee9753fdd908871ff145a6447ac3f372ae0d312f809b999dc48acaa610")
    kernels["var53c37k2-auto"] = ("xnu27-var53c37k1", "7c6d4eee9753fdd908871ff145a6447ac3f372ae0d312f809b999dc48acaa610")
    kernels["var51f-hid"] = kernels["var51d-hid"]
    kernels["var51f-drag"] = ("xnu27-touch-drag", "876570dac9e1386a66b9dbea314ffff32810f1c38b0d01b1581d1deb3021c488")
    kernels["var51a-demand-early"] = kernels["var51a-demand"]
    kernels["var51a-upl-long"] = kernels["var51a-upl"]
    kernels["var53c37z18t345-auto"] = kernels["var53c37z18-auto"]
    kernels["var53c37z19-auto"] = kernels["var53c37z18-auto"]
    kernels["var53c37z18a-auto"] = ("xnu27-var53c37z18a", "09f5eb7401ef004a6f4d133947a6e7c46f97a72a9d66d51a69cc3615fd6f8188")
    kernels["var53c37z19a-auto"] = kernels["var53c37z18a-auto"]
    kernels["var53c37z19b-auto"] = kernels["var53c37z18a-auto"]
    kernels["var53c37z20-auto"] = ("xnu27-var53c37z20", "648922ac916951209bc595b3e581c97c36b4e02aa5d44b9a14428e9da51db822")
    kernels["var53c37z20a-auto"] = ("xnu27-var53c37z20", "648922ac916951209bc595b3e581c97c36b4e02aa5d44b9a14428e9da51db822")
    kernels["var53c37z20a2-auto"] = ("xnu27-var53c37z20a2", "708eebabbef8c4cc5fc768eac2409e09e03fba1c46cacd0ea332055971454ac8")
    kernels["var53c37z20a3-auto"] = ("xnu27-var53c37z20a2", "708eebabbef8c4cc5fc768eac2409e09e03fba1c46cacd0ea332055971454ac8")
    kernels["var53c37z20f-auto"] = ("xnu27-var53c37z20f", "7d19d775c468575bcc4798f67b97e8cc22b2bca0ab103654b8bb70dbbc48a538")
    kernels["var53c37z20g-auto"] = kernels["var53c37z20f-auto"]
    kernels["var53c37z21a-auto"] = ("xnu27-var53c37z21a", "c6c253c353cc65f03ac5a7e44e3a60c00b4f89c669ffc7f81c2fc02924b8fdbd")
    kernels["var53c37z21b-auto"] = kernels["var53c37z21a-auto"]
    if variant in ("var53c37z23-auto", "var53c37z24-auto"):
        z23 = runpy.run_path(str(ROOT / "tools/manet_z23_session.py"))
        kernels[variant] = ("xnu27-var53c37z23", z23["KERNEL"])
    if variant in ("var53c37z22-auto","var53c37z22a-auto", "var53c37z22b-auto", "var53c37z22c-auto", "var53c37z22d-auto"):
        z22 = runpy.run_path(str(ROOT / "tools/manet_z22_session.py"))
        kernels[variant] = ("xnu27-var53c37z22", z22["KERNEL"])
    kernels["var53c37z21-auto"] = ("xnu27-var53c37z21", "1a0f066c4c4cf6f8c1d17642df20978b319fa5641dbcbe36493d20570dbb505b")
    kernels["var53c37z20e-auto"] = ("xnu27-var53c37z20e", "29ce11265065194f0f4af34c28e988c6f78189c711ac5d72004e7a2983badb4f")
    kernels["var53c37z20d-auto"] = ("xnu27-var53c37z20d", "ba877379830ca1c11e2800fa9f49280f0230c58744cb4146c41927b4cc8ca4cd")
    kernels["var53c37z20c-auto"] = ("xnu27-var53c37z20c", "adc3446645f8aa95f0db1483450e024bba954c108a413479660ebaa1fe8da662")
    kernels["var53c37z20b-auto"] = ("xnu27-var53c37z20b", "ae575ef635b45c1084ef11d53889a3df6a68c4159f0c335f127155f08224d9c9")
    kernels["var53c37z20a9-auto"] = ("xnu27-var53c37z20a9", "338266749db8a11b65ea3bbd4b79dae478a190ab0e918dd1e97fc6f51aff31b3")
    kernels["var53c37z20a8-auto"] = ("xnu27-var53c37z20a8", "3ee3dd67404ad6c961af08352259fb2f1498788e67055f735a4dfa16e53f25a9")
    kernels["var53c37z20a7-auto"] = ("xnu27-var53c37z20a7", "ae0b5e90846628e5c07168cf118a018f6bc9755f73455ee621ef94078357145f")
    kernels["var53c37z20a6r1-auto"] = kernels["var53c37z20a3-auto"]
    kernels["var53c37z20a5-auto"] = kernels["var53c37z20a3-auto"]
    if variant in ("var53c37z18t345-auto","var53c37z19-auto"):
        raise ValueError("Archived mismatched GPU deadline. Use z18a or z19a.")
    if variant in ("var53c37z21-auto", "var53c37z21a-auto", "var53c37z21b-auto", "var53c37z22-auto", "var53c37z22a-auto", "var53c37z22b-auto", "var53c37z22c-auto", "var53c37z22d-auto", "var53c37z23-auto", "var53c37z24-auto", "var53c37z18a-auto","var53c37z20a2-auto", "var53c37z20a3-auto", "var53c37z20g-auto", "var53c37z20f-auto", "var53c37z20e-auto", "var53c37z20d-auto", "var53c37z20c-auto", "var53c37z20b-auto", "var53c37z20a9-auto", "var53c37z20a8-auto", "var53c37z20a7-auto", "var53c37z20a6r1-auto", "var53c37z20a5-auto", "var53c37z20a-auto", "var53c37z20-auto", "var53c37z19b-auto", "var53c37z19a-auto"):
        verify=runpy.run_path(str(ROOT/"tools/manet_z18a_profile.py"))["verify"]
        verify(ROOT/"dist"/kernels[variant][0],seconds,options,(
            "9dd3e3b0dceb350513b44209fa39e8d8ad8026dd5ef74f8689154de4486146f2",
            "0a1aad782ecf493b780f51118952d02949bf1f914b8135e69219389302cc7f51"))
        print("Verified A750 startup and mapping deadline",seconds,flush=True)
    if variant in kernels:
        folder, digest = kernels[variant]
        kernel = (ROOT / "dist" / folder / "mach.development.bcm2837").read_bytes()
        if sum(n == "kernel" for n, _ in entries) != 1 or hashlib.sha256(kernel).hexdigest() != digest:
            raise ValueError("Expected verified manet cctools build")
        entries = [(n, kernel if n == "kernel" else b) for n, b in entries]
    if variant in ("var50b-n104", "var50b-n104-long") or variant in kernels:
        # Match the device tree to the actual iPhone12,1 24B119 firmware.
        # This hash was checked against the IPSW's DeviceTree.n104ap.im4p.
        dt = runpy.run_path(str(ROOT / "hk/arch/arm64/boot/mkidentity.py"))
        blob = dt["blob"](*dt["identity"]((ROOT / "ios27/DeviceTree.bin").read_bytes()))
        if ("identity" in dict(entries) or hashlib.sha256(blob).hexdigest() !=
                "5db5f94543d424b85e90685cfc0cea18cd3701f29fc6cc5ce872d10adb6b34b4"):
            raise ValueError("Unexpected device tree")
        entries.append(("identity", blob))
    data = repack["build"](entries, prefix + options, [])
    if [e for e in repack["parse"](data) if e[0] != "cmdline"] != [e for e in entries if e[0] != "cmdline"]:
        raise ValueError("Kernel differs")
    if not payload.exists():
        with payload.open("xb") as dest:
            dest.write(data)
    if payload.read_bytes() != data:
        raise ValueError(f"Existing {payload} differs")
    print(payload.name, len(data), hashlib.sha256(data).hexdigest(), flush=True)
    return payload


def input_version(variant, *, startup=False, stage_only=False):
    """Resolve the profile to its APFS build without producing files or touching a device."""
    if startup and variant not in ("var53c37z21-auto", "var53c37z21a-auto", "var53c37z21b-auto", "var53c37z22-auto", "var53c37z22a-auto", "var53c37z22b-auto", "var53c37z22c-auto", "var53c37z22d-auto", "var53c37z23-auto", "var53c37z24-auto", "var53c37z18a-auto", "var53c37z20a2-auto", "var53c37z20a3-auto", "var53c37z20g-auto", "var53c37z20f-auto", "var53c37z20e-auto", "var53c37z20d-auto", "var53c37z20c-auto", "var53c37z20b-auto", "var53c37z20a9-auto", "var53c37z20a8-auto", "var53c37z20a7-auto", "var53c37z20a6r1-auto", "var53c37z20a5-auto", "var53c37z20a-auto", "var53c37z20-auto", "var53c37z19b-auto", "var53c37z19a-auto", "var53c37z19-auto", "var53c37z18t345-auto", "var53c37z18-auto", "var53c37z17-auto", "var53c37z16f1-auto", "var53c37z16f-auto", "var53c37z16e-auto", "var53c37z16d-auto", "var53c37z16c-auto", "var53c37z16b-auto", "var53c37z16a-auto", "var53c37z16-auto", "var53c37z15b-auto", "var53c37z15a-auto", "var53c37z15-auto", "var53c37z14c-auto", "var53c37z14b-auto", "var53c37z14at285-auto", "var53c37z14a-auto", "var53c37z14-auto", "var53c37z13-auto", "var53c37z12a-auto", "var53c37z12-auto", "var53c37z11-auto", "var53c37z10-auto", "var53c37z9a-auto", "var53c37z9-auto", "var53c37z8-auto", "var53c37z7-auto", "var53c37z6-auto", "var53c37z2b-auto", "var53c37z3-auto", "var53c37z3a-auto", "var53c37z4-auto", "var53c37z4a-auto", "var53c37z5a-auto", "var53c37z5-auto"):
        raise ValueError("Startup expects the checked iOS 27.2 z2b, z3, z3a, z4, z4a, z5, z5a, z6, z7, z8, z9, z9a, z10, z11, z12, z12a, z13, z14, z14a, z14at285, z14b, z14c, z15, z15a, z15b, z16, z16a, z16b, z16c, z16d, z16e, z16f, z16f1 or z17 pair")
    if stage_only and not startup:
        raise ValueError("Stage only works with a Startup loader")
    inputs = "var51j" if variant in ("var52a-clocks", "var52b-cx", "var52c-xo", "var52d-sample", "var52e-ao", "var52g-map", "var52h-stage", "var52i-tcm", "var52j-word", "var52k-blocks", "var52l-together", "var52m-smmu", "var52n-cb2", "var52n2-check", "var52o-fields", "var52q-pool", "var52r-guard", "var52s-hfi", "var52t-loop", "var52u-gbif", "var52w-timed", "var52y-pll", "var52z-xo", "var53a-clock", "var53b1-platform", "var53b2-platform", "var53b3-fault", "var53b4-fields", "var53b5-format", "var53b5a-format", "var53b5b-restore", "var53b5c-disabled", "var53b5d-tcm", "var53b5e-empty", "var53b5f-gmu", "var53b5g-start", "var53b5h-hfi", "var53b5i-tables", "var53b5j-core", "var53b5k-core", "var53b5l-snapshot", "var53b5m-fixed", "var53b5n-sleepdiag", "var53b5o-clearfirst", "var53b5p-idlediag", "var53b5q-ifpc", "var53b5r-tcsdiag", "var53b5s-rscdiag", "var53b5t-firstboot", "var53b5u-start", "var53b5v-gx", "var53b5w-oob", "var53b5x-rbbm", "var53b5y-gxmap", "var53b5z-gxcheck", "var53c-cp", "var53c1-direct", "var53c2-a2d", "var53c3-linear", "var53c4-pixel", "var53c5-state", "var53c6-rb", "var53c6a-ccu", "var53c7-clean", "var53c8-bus", "var53c9-cold", "var53c9a-zap", "var53c10-rect", "var53c11-bgra", "var53c12-swap", "var53c13-async", "var53c14-ring", "var53c14a-split", "var53c15-sleep", "var53c15a-cycle", "var53c16-restart", "var53c16a-restart", "var53c17-stop", "var53c17a-stop", "var53c17b-stop", "var53c18-rebind", "var53c19-service", "var53c20-worker", "var53c21-layer", "var53c22-pair", "var53c22a-pair", "var53c22b-pair", "var53c22c-pair", "var53c22d-pair", "var53c23-reuse", "var53c24-stream", "var53c24a-warm", "var53c24b-size", "var53c25-loop", "var53c25a-bbd", "var53c25b-late", "var53c25c-late", "var53c26a-fifo", "var53c26b-grid", "var53c27-link", "var53c28-scale", "var53c29-tiles", "var53c29a-band", "var53c30-wide", "var53c31-reuse", "var53c31a-fast", "var53c32-four", "var53c32a-early", "var53c33-pipe", "var53c33a-match", "var53c34-order", "var53c34a-chunks", "var53c35-motion", "var53c35a-drag", "var53c35b-linkdrag", "var53c35c-touch") else variant.split("-")[0]
    if variant == "var53c37n3-auto":
        inputs = "var53c37n3"
    if variant == "var53c37j-auto":
        inputs = "var53c37i"
    if variant == "var53c37k-auto":
        inputs = "var53c37j1"
    if variant in ("var53c37k1-auto","var53c37k2-auto"):
        inputs = "var53c37j1"
    if variant == "var53c37k3-auto":
        inputs = "var53c37j1"
    if variant == "var53c37l1-auto":
        inputs = "var53c37l"
    if variant in ("var53c37l2-auto","var53c37n-auto","var53c37n1-auto","var53c37n2-auto"):
        inputs = "var53c37l"
    if variant == "var53c37l3-auto":
        inputs = "var53c37l"
    if variant == "var53c37l4-auto":
        inputs = "var53c37l"
    if variant in ("var53c37l5-auto","var53c37l6-auto","var53c37l7-auto","var53c37m-auto","var53c37n4-auto","var53c37o-auto","var53c37o1-auto","var53c37p-auto","var53c37q-auto","var53c37r-auto","var53c37r1-auto","var53c37s-auto","var53c37s6-auto","var53c37t-auto","var53c37t1-auto","var53c37u-auto","var53c37v-auto","var53c37w-auto","var53c37w1-auto","var53c37x-auto","var53c37x1-auto","var53c37x2-auto"):
        inputs = "var53c37l"
    if variant == "var53c37y-auto":
        inputs = "var53c37y"
    if variant == "var53c37y1-auto":
        inputs = "var53c37y1"
    if variant == "var53c37y2-auto":
        inputs = "var53c37y2"
    if variant == "var53c37z-auto":
        inputs = "var53c37z"
    if variant == "var53c37z1-auto":
        inputs = "var53c37z1"
    if variant == "var53c37z2-auto":
        inputs = "var53c37z2"
    if variant == "var53c37z2a-auto":
        inputs = "var53c37z2a"
    if variant == "var53c37z2b-auto":
        inputs = "var53c37z2b"
    if variant in ("var53c37z3-auto", "var53c37z3a-auto", "var53c37z4-auto", "var53c37z4a-auto", "var53c37z5a-auto", "var53c37z5-auto"):
        inputs = "var53c37z3"
    if variant in ("var53c37z14a-auto", "var53c37z14at285-auto"):
        inputs = "var53c37z14"
    if variant == "var53c37z14b-auto":
        inputs = "var53c37z14"
    if variant == "var53c37z14c-auto":
        inputs = "var53c37z14"
    if variant in ("var53c37z15a-auto", "var53c37z15b-auto"):
        inputs = "var53c37z15"
    if variant == "var53c37z16a-auto":
        inputs = "var53c37z16"
    if variant=="var53c37z20-auto":
        inputs="var53c37z19b"
    if variant=="var53c37z19a-auto":
        inputs="var53c37z19"
    if variant in ("var53c37z18t345-auto","var53c37z18a-auto"):
        inputs = "var53c37z18"
    if variant in ("var53c37z20g-auto", "var53c37z20f-auto", "var53c37z20e-auto", "var53c37z20d-auto", "var53c37z20c-auto", "var53c37z20b-auto", "var53c37z20a9-auto","var53c37z20a8-auto"):
        inputs = "var53c37z20a7"
    return inputs


def run(variant, payload, suffix, *, startup=False, verify_only=False, stage_only=False, allow_awake=False):
    inputs = input_version(variant, startup=startup, stage_only=stage_only)
    image = ROOT / "tmp" / inputs / "system.apfs"
    if not image.exists():
        # Older completed images were archived to the data drive to keep the
        # workspace build volume free. They remain byte-for-byte runnable.
        archived = Path("E:/ios-archive/work") / f"system27-{inputs}.apfs"
        if archived.is_file():
            image = archived
    if variant == "var49x-private":
        # Validate the exact historical control and finish reading the archive
        # before rebooting. The archive may be busy packing the next image.
        with tempfile.TemporaryDirectory(dir=ROOT / "dist") as scratch:
            local = Path(scratch) / "system.apfs"
            digest = hashlib.sha256()
            with image.open("rb") as src, local.open("xb") as dst:
                while chunk := src.read(4 << 20):
                    dst.write(chunk)
                    digest.update(chunk)
            if digest.hexdigest() != "6efa831fa081dd17e104a467192a48aa1c591e8df4d2cc0c81902e97bc8dd9bc":
                raise ValueError("var49x control image has changed")
            print("Verified var49x reference image", flush=True)
            return run_image(variant, payload, suffix, local, image.parent)
    return run_image(variant, payload, suffix, image, ROOT / "tmp" / inputs,
                     startup=startup, verify_only=verify_only, stage_only=stage_only, allow_awake=allow_awake)


def image_digest(image, progress=None):
    with image.open("rb") as src:
        if progress is None:
            return hashlib.file_digest(src, "sha256").hexdigest()
        total, last = image.stat().st_size, 0.0
        digest = hashlib.sha256()
        while block := src.read(4 << 20):
            digest.update(block)
            now = time.monotonic()
            if now - last >= 0.25:
                progress(src.tell(), total)
                last = now
        progress(src.tell(), total)
        return digest.hexdigest()


def recover_startup(name):
    """Best-effort recovery after an interrupted RAM session. Never repeat a boot or run."""
    def fb(*args, timeout=10):
        return subprocess.check_output([driver["FB"], *args], stderr=subprocess.STDOUT,
                                       timeout=timeout, text=True, errors="replace").split()
    devices = fb("devices")
    if not devices:
        return
    if devices == [SERIAL, "fastboot"]:
        if fb("-s", SERIAL, "getvar", "product")[:2] != ["product:", "manet"]:
            raise RuntimeError("Cannot identify bootloader for recovery")
        fb("-s", SERIAL, "reboot")
        return
    if devices != ["xnuloader", "fastboot"]:
        raise RuntimeError("Cannot identify single loader for recovery")
    for key, value in (("product","xnuloader"), ("board","manet")):
        if fb("-s", "xnuloader", "getvar", key)[:2] != [key+":", value]:
            raise RuntimeError("Unknown loader for recovery")
    log = ROOT / "dist" / f"xnu-{name}-recovery.log"
    try:
        if not log.exists():
            fb("-s", "xnuloader", "oem", "log")
            fb("-s", "xnuloader", "get_staged", log, timeout=90)
            print("Recovered", log, log.stat().st_size, "bytes", flush=True)
    finally:
        fb("-s", "xnuloader", "reboot")


def run_image(variant, payload, suffix, image, inputs, *, startup=False, verify_only=False, stage_only=False,
              allow_awake=False, hash_progress=None):
    if variant == "var53c37z22-auto" and (startup != "fv896" or stage_only or inputs.name != "var53c37z22"):
        raise ValueError("Expected the z22 RAM2c recovery profile and its own APFS")
    if variant == "var53c37z22a-auto" and (startup != "fv896" or stage_only or inputs.name != "var53c37z22a"):
        raise ValueError("Expected the z22a RAM2c recovery profile and its own APFS")
    if variant == "var53c37z22b-auto" and (startup != "fv896" or stage_only or inputs.name != "var53c37z22b"):
        raise ValueError("Expected the z22b RAM2c recovery profile and its own APFS")
    if variant == "var53c37z22c-auto" and (startup != "fv896" or stage_only or inputs.name != "var53c37z22c"):
        raise ValueError("Expected the z22c RAM2c recovery profile and its own APFS")
    if variant == "var53c37z22d-auto" and (startup != "fv896" or stage_only or inputs.name != "var53c37z22d"):
        raise ValueError("Expected the z22d RAM2c recovery profile and its own APFS")
    if variant == "var53c37z23-auto" and (startup != "fv896" or stage_only or inputs.name != "var53c37z23"):
        raise ValueError("Expected the z23 RAM2c recovery profile and its own APFS")
    if variant == "var53c37z24-auto" and (startup != "fv896" or stage_only or suffix not in ('','b') or inputs.name != "var53c37z24"):
        raise ValueError("Expected the z24 RAM2c recovery profile and its own APFS")
    diagnostic24=variant in ('var53c37z24d-auto','var53c37z24early-auto','var53c37z24p-auto')
    if variant=='var53c37z109-auto':
        import manet_z109_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z109 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z108-auto':
        import manet_z108_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z108 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z107-auto':
        import manet_z107_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z107 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z106-auto':
        import manet_z106_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z106 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z105-auto':
        import manet_z105_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z105 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z104-auto':
        import manet_z104_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z104 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z103-auto':
        import manet_z103_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z103 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z102-auto':
        import manet_z102_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z102 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z101-auto':
        import manet_z101_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z101 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z100-auto':
        import manet_z100_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z100 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z99-auto':
        import manet_z99_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z99 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z98-auto':
        import manet_z98_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z98 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z97-auto':
        import manet_z97_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z97 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z96-auto':
        import manet_z96_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z96 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z95-auto':
        import manet_z95_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z95 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z94-auto':
        import manet_z94_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z94 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z93-auto':
        import manet_z93_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z93 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z92-auto':
        import manet_z92_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z92 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z91-auto':
        import manet_z91_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z91 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z90-auto':
        import manet_z90_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z90 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z89-auto':
        import manet_z89_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z89 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z88-auto':
        import manet_z88_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z88 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z87-auto':
        import manet_z87_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z87 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z86-auto':
        import manet_z86_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z86 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z85b-auto':
        import manet_z85b_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z85b diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z85-auto':
        import manet_z85_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z85 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z84-auto':
        import manet_z84_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z84 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z83-auto':
        import manet_z83_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z83 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z82-auto':
        import manet_z82_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z82 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z81-auto':
        import manet_z81_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z81 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z80b-auto':
        import manet_z80b_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z80b diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z80-auto':
        import manet_z80_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z80 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z79-auto':
        import manet_z79_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z79 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z78-auto':
        import manet_z78_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z78 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z77-auto':
        import manet_z77_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z77 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z76-auto':
        import manet_z76_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z76 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z75b-auto':
        import manet_z75b_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z75b diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z75-auto':
        import manet_z75_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z75 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z74-auto':
        import manet_z74_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z74 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z73-auto':
        import manet_z73_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z73 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z72b-auto':
        import manet_z72b_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z72b diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z72-auto':
        import manet_z72_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z72 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z71-auto':
        import manet_z71_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z71 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z70-auto':
        import manet_z70_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z70 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z69-auto':
        import manet_z69_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z69 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z68-auto':
        import manet_z68_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z68 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z67-auto':
        import manet_z67_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z67 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z66-auto':
        import manet_z66_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z66 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z65-auto':
        import manet_z65_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z65 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z64-auto':
        import manet_z64_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z64 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z63-auto':
        import manet_z63_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z63 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z62-auto':
        import manet_z62_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z62 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z61-auto':
        import manet_z61_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z61 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z60-auto':
        import manet_z60_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z60 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z59-auto':
        import manet_z59_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z59 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z58-auto':
        import manet_z58_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z58 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z57-auto':
        import manet_z57_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z57 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z56-auto':
        import manet_z56_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z56 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z55-auto':
        import manet_z55_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z55 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z54-auto':
        import manet_z54_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z54 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z53-auto':
        import manet_z53_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z53 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z52-auto':
        import manet_z52_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z52 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z51-auto':
        import manet_z51_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z51 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z50-auto':
        import manet_z50_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z50 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z49-auto':
        import manet_z49_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z49 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z48-auto':
        import manet_z48_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z48 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z47-auto':
        import manet_z47_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z47 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z46-auto':
        import manet_z46_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z46 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z45-auto':
        import manet_z45_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z45 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z44-auto':
        import manet_z44_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z44 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z43-auto':
        import manet_z43_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z43 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z42-auto':
        import manet_z42_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z42 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z41-auto':
        import manet_z41_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z41 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z40-auto':
        import manet_z40_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z40 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z39-auto':
        import manet_z39_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z39 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z38-auto':
        import manet_z38_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z38 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z37-auto':
        import manet_z37_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z37 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z36-auto':
        import manet_z36_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z36 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z35-auto':
        import manet_z35_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z35 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z34-auto':
        import manet_z34_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z34 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z33-auto':
        import manet_z33_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z33 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z32-auto':
        import manet_z32_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z32 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z31-auto':
        import manet_z31_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z31 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z30-auto':
        import manet_z30_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z30 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z29-auto':
        import manet_z29_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z29 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z28-auto':
        import manet_z28_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z28 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z63r-auto':
        import manet_z63r_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z63r diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z27r-auto':
        import manet_z27r_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z27r diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z27-auto':
        import manet_z27_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z27 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z26-auto':
        import manet_z26_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z26 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif variant=='var53c37z25-auto':
        import manet_z25_session as early24
        if startup!='fv896' or stage_only or suffix or inputs!=early24.INPUTS or image!=inputs/'system.apfs':
            raise ValueError('Expected isolated z25 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    elif diagnostic24:
        import manet_z24d_session as early24
        if (startup!='fv896' or stage_only or suffix or inputs!=ROOT/'tmp'/'var53c37z24'
                or image!=inputs/'system.apfs'):
            raise ValueError('Expected isolated z24 diagnostic boot')
        seconds=early24.VARIANTS[variant]+6
    else:
        seconds = PROFILES[variant][0] + 6
    tag = {False:"", True:"-startup-ram1", "fv":"-startup-ram2a", "fv896":"-startup-ram2c"}[startup]
    name = f"{variant}{tag}-container-t{seconds}{suffix}"
    if stage_only:
        name += "-stage"
    if not verify_only and any((ROOT / "dist" / file).exists() for file in (f"xnu-{name}.log", f"{name}.out")):
        raise FileExistsError(name)
    if not 4600000000 <= image.stat().st_size <= 4700000000:
        raise ValueError("Unexpected image size")
    builder = runpy.run_path(str(ROOT / "tools/container-image.py"))
    if inputs.name in ("var53c37z20a2", "var53c37z20a3", "var53c37z21", "var53c37z21a", "var53c37z21b", "var53c37z22", "var53c37z22a", "var53c37z22b", "var53c37z22c", "var53c37z22d", "var53c37z23", "var53c37z80","var53c37z81","var53c37z82","var53c37z83","var53c37z84","var53c37z85","var53c37z86","var53c37z87","var53c37z88","var53c37z89","var53c37z90","var53c37z91","var53c37z92","var53c37z93","var53c37z94","var53c37z95","var53c37z96","var53c37z97","var53c37z98","var53c37z99","var53c37z100","var53c37z101","var53c37z102","var53c37z103","var53c37z104","var53c37z105","var53c37z106","var53c37z107","var53c37z108","var53c37z109", "var53c37z79", "var53c37z78", "var53c37z77", "var53c37z76", "var53c37z75", "var53c37z74", "var53c37z73", "var53c37z72", "var53c37z70", "var53c37z69", "var53c37z68", "var53c37z67", "var53c37z66", "var53c37z65", "var53c37z64", "var53c37z63", "var53c37z62", "var53c37z61", "var53c37z60", "var53c37z59", "var53c37z58", "var53c37z57", "var53c37z56", "var53c37z55", "var53c37z54", "var53c37z53", "var53c37z52", "var53c37z51", "var53c37z50", "var53c37z49", "var53c37z48", "var53c37z47", "var53c37z46", "var53c37z45", "var53c37z44", "var53c37z43", "var53c37z42", "var53c37z41", "var53c37z40", "var53c37z39", "var53c37z38", "var53c37z37", "var53c37z36", "var53c37z35", "var53c37z34", "var53c37z33", "var53c37z32", "var53c37z31", "var53c37z30", "var53c37z29", "var53c37z28", "var53c37z27", "var53c37z26", "var53c37z25", "var53c37z24", "var53c37z20a7", "var53c37z20a6r1", "var53c37z20a5", "var53c37z20a", "var53c37z19b", "var53c37z19", "var53c37z18", "var53c37z17", "var53c37z16f1", "var53c37z16f", "var53c37z16e", "var53c37z16d", "var53c37z16c", "var53c37z16b", "var53c37z16", "var53c37z15", "var53c37z14", "var53c37z13", "var53c37z12a", "var53c37z12", "var53c37z11", "var53c37z10", "var53c37z9a", "var53c37z9", "var53c37z8", "var53c37z7", "var53c37z6", "var49z", "var50a", "var50b", "var51a", "var51b", "var51c", "var51d", "var51e", "var51f", "var51g", "var51h", "var51i", "var51j", "var53c36", "var53c36a", "var53c37", "var53c37a", "var53c37b", "var53c37c", "var53c37d", "var53c37e", "var53c37f", "var53c37f1", "var53c37g", "var53c37g1", "var53c37h", "var53c37i", "var53c37j1", "var53c37l", "var53c37n3", "var53c37y", "var53c37y1", "var53c37y2", "var53c37z", "var53c37z1", "var53c37z2", "var53c37z2a", "var53c37z2b", "var53c37z3"):
        expected = builder["prepare"](ROOT / "tmp/var49y")
        lib_version = "var50a" if inputs.name == "var50b" else inputs.name
        if inputs.name in ("var53c37z9", "var53c37z9a", "var53c37z10", "var53c37z20a2", "var53c37z20a3", "var53c37z21", "var53c37z21a", "var53c37z21b", "var53c37z22", "var53c37z22a", "var53c37z22b", "var53c37z22c", "var53c37z22d", "var53c37z23", "var53c37z80","var53c37z81","var53c37z82","var53c37z83","var53c37z84","var53c37z85","var53c37z86","var53c37z87","var53c37z88","var53c37z89","var53c37z90","var53c37z91","var53c37z92","var53c37z93","var53c37z94","var53c37z95","var53c37z96","var53c37z97","var53c37z98","var53c37z99","var53c37z100","var53c37z101","var53c37z102","var53c37z103","var53c37z104","var53c37z105","var53c37z106","var53c37z107","var53c37z108","var53c37z109", "var53c37z79", "var53c37z78", "var53c37z77", "var53c37z76", "var53c37z75", "var53c37z74", "var53c37z73", "var53c37z72", "var53c37z70", "var53c37z69", "var53c37z68", "var53c37z67", "var53c37z66", "var53c37z65", "var53c37z64", "var53c37z63", "var53c37z62", "var53c37z61", "var53c37z60", "var53c37z59", "var53c37z58", "var53c37z57", "var53c37z56", "var53c37z55", "var53c37z54", "var53c37z53", "var53c37z52", "var53c37z51", "var53c37z50", "var53c37z49", "var53c37z48", "var53c37z47", "var53c37z46", "var53c37z45", "var53c37z44", "var53c37z43", "var53c37z42", "var53c37z41", "var53c37z40", "var53c37z39", "var53c37z38", "var53c37z37", "var53c37z36", "var53c37z35", "var53c37z34", "var53c37z33", "var53c37z32", "var53c37z31", "var53c37z30", "var53c37z29", "var53c37z28", "var53c37z27", "var53c37z26", "var53c37z25", "var53c37z24", "var53c37z20a7", "var53c37z20a6r1", "var53c37z20a5", "var53c37z20a", "var53c37z19b", "var53c37z19", "var53c37z18", "var53c37z17", "var53c37z16f1", "var53c37z16f", "var53c37z16e", "var53c37z16d", "var53c37z16c", "var53c37z16b", "var53c37z16", "var53c37z15", "var53c37z14", "var53c37z13", "var53c37z12a", "var53c37z12", "var53c37z11"):
            z9 = runpy.run_path(str(ROOT / "tools" / f"manet_{inputs.name}_image.py"))
            expected.update(z9["checked_inputs"]())
        else:
            expected[builder["LIB"]] = (ROOT / "tmp" / f"libhakios26.{lib_version}-native.dylib").read_bytes()
        if inputs.name in ("var53c37z20a2", "var53c37z20a3", "var53c37z21", "var53c37z21a", "var53c37z21b", "var53c37z22", "var53c37z22a", "var53c37z22b", "var53c37z22c", "var53c37z22d", "var53c37z23", "var53c37z80","var53c37z81","var53c37z82","var53c37z83","var53c37z84","var53c37z85","var53c37z86","var53c37z87","var53c37z88","var53c37z89","var53c37z90","var53c37z91","var53c37z92","var53c37z93","var53c37z94","var53c37z95","var53c37z96","var53c37z97","var53c37z98","var53c37z99","var53c37z100","var53c37z101","var53c37z102","var53c37z103","var53c37z104","var53c37z105","var53c37z106","var53c37z107","var53c37z108","var53c37z109", "var53c37z79", "var53c37z78", "var53c37z77", "var53c37z76", "var53c37z75", "var53c37z74", "var53c37z73", "var53c37z72", "var53c37z70", "var53c37z69", "var53c37z68", "var53c37z67", "var53c37z66", "var53c37z65", "var53c37z64", "var53c37z63", "var53c37z62", "var53c37z61", "var53c37z60", "var53c37z59", "var53c37z58", "var53c37z57", "var53c37z56", "var53c37z55", "var53c37z54", "var53c37z53", "var53c37z52", "var53c37z51", "var53c37z50", "var53c37z49", "var53c37z48", "var53c37z47", "var53c37z46", "var53c37z45", "var53c37z44", "var53c37z43", "var53c37z42", "var53c37z41", "var53c37z40", "var53c37z39", "var53c37z38", "var53c37z37", "var53c37z36", "var53c37z35", "var53c37z34", "var53c37z33", "var53c37z32", "var53c37z31", "var53c37z30", "var53c37z29", "var53c37z28", "var53c37z27", "var53c37z26", "var53c37z25", "var53c37z24", "var53c37z20a7", "var53c37z20a6r1", "var53c37z20a5", "var53c37z20a", "var53c37z19b", "var53c37z19", "var53c37z18", "var53c37z17", "var53c37z16f1", "var53c37z16f", "var53c37z16e", "var53c37z16d", "var53c37z16c", "var53c37z16b", "var53c37z16", "var53c37z15", "var53c37z14", "var53c37z13", "var53c37z12a", "var53c37z12", "var53c37z11", "var53c37z10", "var53c37z9a", "var53c37z9", "var53c37z8", "var53c37z7", "var53c37z6", "var50b", "var51a", "var51b", "var51c", "var51d", "var51e", "var51f", "var51g", "var51h", "var51i", "var51j", "var53c36", "var53c36a", "var53c37", "var53c37a", "var53c37b", "var53c37c", "var53c37d", "var53c37e", "var53c37f", "var53c37f1", "var53c37g", "var53c37g1", "var53c37h", "var53c37i", "var53c37j1", "var53c37l", "var53c37n3", "var53c37y", "var53c37y1", "var53c37y2", "var53c37z", "var53c37z1", "var53c37z2", "var53c37z2a", "var53c37z2b", "var53c37z3"):
            comm = runpy.run_path(str(ROOT / "tools/restore-commcenter.py"))
            expected[comm["program"]] = comm["stock"].read_bytes()
            if hashlib.sha256(expected[comm["program"]]).hexdigest() != comm["program_hash"]:
                raise ValueError("Unexpected CommCenter release")
        if not (inputs / "verified.sha256").is_file():
            raise ValueError("Missing image verification record")
        if inputs.name == "var53c37z9" and (inputs / "verified.sha256").read_text().strip() != (
                "b22d5331a343835540632d840762e1a113fec79a0fb450c81fda329c19608a69"):
            raise ValueError("Unexpected z9 image record")
        if inputs.name == "var53c37z9a" and (inputs / "verified.sha256").read_text().strip() != (
                "85703f0431b7db750d981a338d25e0d78b93ce1baaea971cc359423ca892a743"):
            raise ValueError("Unexpected z9a image record")
        if inputs.name == "var53c37z10" and (inputs / "verified.sha256").read_text().strip() != (
                "721a5724a469bbf8b7852a64f22104d6c8e0d7243860f3d4e45f0d2db9e6c51d"):
            raise ValueError("Unexpected z10 image record")
        if inputs.name == "var53c37z11" and (inputs / "verified.sha256").read_text().strip() != (
                "8fcb37659d34aabf301d39ba5af34bd1335161d7cdb9d31b710c2c7db33383dd"):
            raise ValueError("Unexpected z11 image record")
        if inputs.name == "var53c37z12" and (inputs / "verified.sha256").read_text().strip() != (
                "206e936380d9ee18040464641b6a701843eabe6586d1f9642d46f2bb45a83119"):
            raise ValueError("Unexpected z12 image record")
        if inputs.name == "var53c37z12a" and (inputs / "verified.sha256").read_text().strip() != (
                "1c5dfc6228d2b9051998fc302a8ae4ba03166c0696d1d6e73cbbea1cba5f6dba"):
            raise ValueError("Unexpected z12a image record")
        if inputs.name == "var53c37z13" and (inputs / "verified.sha256").read_text().strip() != (
                "5dee591fa85d545c1e033683834c858f947289a73b1a6895953be6315461e478"):
            raise ValueError("Unexpected z13 image record")
        if inputs.name == "var53c37z15" and (inputs / "verified.sha256").read_text().strip() != (
                "56f75a09dbdbc2c5ae2b0d9ce99621575fb64ee03be00917086a14b6a6ac5b37"):
            raise ValueError("Unexpected z15 image record")
        if inputs.name == "var53c37z16" and (inputs / "verified.sha256").read_text().strip() != (
                "7582c0e6d02ecfcc90430f507ae53a506cb47fe2bf3c96f944a71de67f112490"):
            raise ValueError("Unexpected z16 image record")
        if inputs.name == "var53c37z16b" and (inputs / "verified.sha256").read_text().strip() != (
                "4c4063c289998acb426f7fcb2b82fab4c1f44714a1c5a48b8c36bcf2990b6bc8"):
            raise ValueError("Unexpected z16b image record")
        if inputs.name == "var53c37z16c" and (inputs / "verified.sha256").read_text().strip() != (
                "7bb002392b663e7da27ba927e085412333f9b36cafec4e686598c51c232dc615"):
            raise ValueError("Unexpected z16c image record")
        if inputs.name == "var53c37z16d" and (inputs / "verified.sha256").read_text().strip() != (
                "9e4701ae0509675c56fc00b7e369e0c0b0cbdfd8a8d32d4af6d9abce7b14ca5c"):
            raise ValueError("Unexpected z16d image record")
        if inputs.name == "var53c37z16e" and (inputs / "verified.sha256").read_text().strip() != (
                "d1a452b222b9343dce049588e17f5922a77152534165401f4e36682790c9a63a"):
            raise ValueError("Unexpected z16e image record")
        if inputs.name == "var53c37z16f" and (inputs / "verified.sha256").read_text().strip() != (
                "923682e74ddbeb694f5ca3a8a13d5fe5252cf8a91f3cbfbbfb3c609144f9ae26"):
            raise ValueError("Unexpected z16f image record")
        if inputs.name == "var53c37z19" and (inputs / "verified.sha256").read_text().strip() != (
                "6da3698da7933728c217f21672bdb06f40b12d181a373cd7f849f6c7c7254d7c"):
            raise ValueError("Unexpected z19 image record")
        if inputs.name == "var53c37z19b" and (inputs / "verified.sha256").read_text().strip() != (
                "fda0f0222c386d70eed155be554316aad94425f43d9cb9a1fdac67f77f821949"):
            raise ValueError("Unexpected z19b image record")
        if inputs.name == "var53c37z20a" and (inputs / "verified.sha256").read_text().strip() != (
                "342d7821fe40171e0ee39b28aa704d4d66b653d725f71e7588210f5fd6171556"):
            raise ValueError("Unexpected z20a image record")
        if inputs.name == "var53c37z20a2" and (inputs / "verified.sha256").read_text().strip() != (
                "2d271edee2c4527fb7080e77e6f20dd5a2b9bc042f815683ca4ee6ac467f95d2"):
            raise ValueError("Unexpected z20a2 image record")
        if inputs.name == "var53c37z20a3" and (inputs / "verified.sha256").read_text().strip() != (
                "4cdd34d56f0129568a818343e18f8206645260da298a87262cc73da7f381d1e5"):
            raise ValueError("Unexpected z20a3 image record")
        if inputs.name == "var53c37z22":
            z22 = runpy.run_path(str(ROOT / "tools/manet_z22_session.py"))
            z22["verified_digest"](inputs)
            z22["verify_payload"](payload)
        if inputs.name == "var53c37z22a":
            z22a = runpy.run_path(str(ROOT / "tools/manet_z22a_session.py"))
            z22a["verified_digest"](inputs)
            z22a["verify_payload"](payload)
        if inputs.name == "var53c37z22b":
            z22b = runpy.run_path(str(ROOT / "tools/manet_z22b_session.py"))
            z22b["verified_digest"](inputs)
            z22b["verify_payload"](payload)
        if inputs.name == "var53c37z22c":
            z22c = runpy.run_path(str(ROOT / "tools/manet_z22c_session.py"))
            z22c["verified_digest"](inputs)
            z22c["verify_payload"](payload)
        if inputs.name == "var53c37z22d":
            z22d = runpy.run_path(str(ROOT / "tools/manet_z22d_session.py"))
            z22d["verified_digest"](inputs)
            z22d["verify_payload"](payload)
        if inputs.name == "var53c37z23":
            z23 = runpy.run_path(str(ROOT / "tools/manet_z23_session.py"))
            z23["verified_digest"](inputs)
            z23["verify_payload"](payload)
        if inputs.name in ("var53c37z25","var53c37z26","var53c37z27","var53c37z28","var53c37z29","var53c37z30","var53c37z31","var53c37z32","var53c37z33","var53c37z34","var53c37z35","var53c37z36","var53c37z37","var53c37z38","var53c37z39","var53c37z40","var53c37z41","var53c37z42","var53c37z43","var53c37z44","var53c37z45","var53c37z46","var53c37z47","var53c37z48","var53c37z49","var53c37z50","var53c37z51","var53c37z52","var53c37z53","var53c37z54","var53c37z55","var53c37z56","var53c37z57","var53c37z58","var53c37z59","var53c37z60","var53c37z61","var53c37z62","var53c37z63","var53c37z64","var53c37z65","var53c37z66","var53c37z67","var53c37z80","var53c37z81","var53c37z82","var53c37z83","var53c37z84","var53c37z85","var53c37z86","var53c37z87","var53c37z88","var53c37z89","var53c37z90","var53c37z91","var53c37z92","var53c37z93","var53c37z94","var53c37z95","var53c37z96","var53c37z97","var53c37z98","var53c37z99","var53c37z100","var53c37z101","var53c37z102","var53c37z103","var53c37z104","var53c37z105","var53c37z106","var53c37z107","var53c37z108","var53c37z109", "var53c37z79", "var53c37z78", "var53c37z77", "var53c37z76", "var53c37z75", "var53c37z74", "var53c37z73", "var53c37z72", "var53c37z70", "var53c37z69", "var53c37z68"):
            early24.verify(variant,payload)
        if inputs.name == "var53c37z24":
            z24 = runpy.run_path(str(ROOT / "tools/manet_z24_session.py"))
            z24["verified_digest"](inputs)
            if diagnostic24:
                early24.verify(variant,payload)
            else:
                z24["verify_payload"](payload)
        if inputs.name == "var53c37z21b":
            from manet_z21b_session import verified_digest as verify_profile_image
            verify_profile_image(inputs)
        if inputs.name == "var53c37z21a":
            from manet_z21a_session import verified_digest as verify_stack_image
            verify_stack_image(inputs)
        if inputs.name == "var53c37z21":
            from manet_z21_session import verified_digest as verify_ca_image
            verify_ca_image(inputs)
        if inputs.name == "var53c37z20a7":
            from manet_z20a7_session import verified_digest as verify_draw_image
            verify_draw_image(inputs)
        if inputs.name == "var53c37z20a6r1":
            from manet_z20a6r1_session import verified_digest as verify_submission_image
            verify_submission_image(inputs)
        if inputs.name == "var53c37z20a5":
            from manet_z20a5_session import verified_digest
            verified_digest(inputs)
        if inputs.name == "var53c37z18" and (inputs / "verified.sha256").read_text().strip() != (
                "819e664057f8b50d74fe8fcaecab17fc3b0eec620ade387ce26fa4f803d94d13"):
            raise ValueError("Unexpected z18 image record")
        if inputs.name == "var53c37z17" and (inputs / "verified.sha256").read_text().strip() != (
                "15e65dfaba06f9a2955947efcc7c280c612841868eb188cfe444f6fc8d7ddb94"):
            raise ValueError("Unexpected z17 image record")
        if inputs.name == "var53c37z16f1" and (inputs / "verified.sha256").read_text().strip() != (
                "ee7a2adfa870e1f29d46ef402c8ad9406b7e5d615b93304137986a645bd2a44f"):
            raise ValueError("Unexpected z16f1 image record")
        if inputs.name == "var53c37z14" and (inputs / "verified.sha256").read_text().strip() != (
                "dea9cd9fe1d8b2f49ec5c448850fc9bd3dfbd9c0fa270904eb1065c4048e90ba"):
            raise ValueError("Unexpected z14 image record")
        if image_digest(image, hash_progress) != (inputs / "verified.sha256").read_text().strip():
            raise ValueError("Image changed after verification")
    else:
        expected = builder["prepare"](inputs)
    if builder["image_files"](image, expected) != expected:
        raise ValueError("APFS readback differs from the named test configuration")
    if builder["TRAMP"] in expected:
        verify = runpy.run_path(str(ROOT / "tools/test_tramp_signature.py"))
        print("Validated library pages:", verify["checked_pages"](expected[builder["TRAMP"]]), flush=True)
        if builder["SURF"] in expected:
            print("Display library and probe pages:",
                  verify["checked_pages"](expected[builder["LIB"]]),
                  verify["checked_pages"](expected[builder["SURF"]]), flush=True)

    if startup:
        _, _, digest = driver["startup_package"](startup)
        if image.stat().st_size != 4675903488:
            raise ValueError("Wrong APFS size for Startup")
        print(tag, "verified:", digest, flush=True)
    if verify_only:
        print("Offline checks passed. No device access.", flush=True)
        return
    if stage_only:
        return driver["run_ram"](name, image, payload, seconds, startup=startup, stage_only=True)

    def adb(*args):
        return subprocess.check_output([ADB, "-s", SERIAL, *args], timeout=15, text=True).strip()
    if adb("shell", "getprop ro.product.device") != "manet" or adb("shell", "getprop sys.boot_completed") != "1":
        raise RuntimeError("Expected manet in Android")
    print(adb("shell", "dumpsys battery | grep -E 'level:|temperature:'"), flush=True)
    if startup:
        power = adb("shell", "dumpsys power | grep mWakefulness=")
        if adb("shell", "getprop ro.boot.slot_suffix") != "_a" or not (
                power in ("mWakefulness=Dozing", "mWakefulness=Asleep") or
                (allow_awake and power=="mWakefulness=Awake")):
            raise RuntimeError("Expected idle manet on original _a slot")
    if variant == "var53c37z20g-auto" and (ROOT / "z20g-cancel-test").exists():
        raise RuntimeError("z20g cancelled before reboot")
    if variant == "var53c37z22-auto":
        z22["claim_boot"](payload)
    if variant == "var53c37z22a-auto":
        z22a["claim_boot"](payload, suffix)
    if variant == "var53c37z22b-auto":
        z22b["claim_boot"](payload)
    if variant == "var53c37z22c-auto":
        z22c["claim_boot"](payload)
    if variant == "var53c37z22d-auto":
        z22d["claim_boot"](payload)
    if variant == "var53c37z23-auto":
        z23["claim_boot"](payload, suffix)
    if variant == "var53c37z24-auto":
        z24["claim_boot"](payload,suffix)
    if diagnostic24 or variant in ("var53c37z25-auto","var53c37z26-auto","var53c37z27-auto","var53c37z27r-auto","var53c37z63r-auto","var53c37z28-auto","var53c37z29-auto","var53c37z30-auto","var53c37z31-auto","var53c37z32-auto","var53c37z33-auto","var53c37z34-auto","var53c37z35-auto","var53c37z36-auto","var53c37z37-auto","var53c37z38-auto","var53c37z39-auto","var53c37z40-auto","var53c37z41-auto","var53c37z42-auto","var53c37z43-auto","var53c37z44-auto","var53c37z45-auto","var53c37z46-auto","var53c37z47-auto","var53c37z48-auto","var53c37z49-auto","var53c37z50-auto","var53c37z51-auto","var53c37z52-auto","var53c37z53-auto","var53c37z54-auto","var53c37z55-auto","var53c37z56-auto","var53c37z57-auto","var53c37z58-auto","var53c37z59-auto","var53c37z60-auto","var53c37z61-auto","var53c37z62-auto","var53c37z63-auto","var53c37z64-auto","var53c37z65-auto","var53c37z66-auto","var53c37z67-auto","var53c37z68-auto","var53c37z69-auto","var53c37z70-auto","var53c37z71-auto","var53c37z72-auto","var53c37z72b-auto","var53c37z73-auto","var53c37z74-auto","var53c37z75-auto","var53c37z75b-auto","var53c37z76-auto","var53c37z77-auto","var53c37z78-auto","var53c37z79-auto","var53c37z80-auto","var53c37z80b-auto","var53c37z81-auto","var53c37z82-auto","var53c37z83-auto","var53c37z84-auto","var53c37z85-auto","var53c37z85b-auto","var53c37z86-auto","var53c37z87-auto","var53c37z88-auto","var53c37z89-auto","var53c37z90-auto","var53c37z91-auto","var53c37z92-auto","var53c37z93-auto","var53c37z94-auto","var53c37z95-auto","var53c37z96-auto","var53c37z97-auto","var53c37z98-auto","var53c37z99-auto","var53c37z100-auto","var53c37z101-auto","var53c37z102-auto","var53c37z103-auto","var53c37z104-auto","var53c37z105-auto","var53c37z106-auto","var53c37z107-auto","var53c37z108-auto","var53c37z109-auto"):
        early24.claim_boot(variant,payload)
    if variant == "var53c37z21b-auto" and (ROOT / "z21b-cancel-test").exists():
        raise RuntimeError("z21b cancelled before reboot")
    if variant == "var53c37z21a-auto" and (ROOT / "z21a-cancel-test").exists():
        raise RuntimeError("z21a cancelled before reboot")
    if variant == "var53c37z21-auto" and (ROOT / "z21-cancel-test").exists():
        raise RuntimeError("z21 cancelled before reboot")
    if variant == "var53c37z20f-auto" and (ROOT / "z20f-cancel-test").exists():
        raise RuntimeError("z20f cancelled before reboot")
    if variant == "var53c37z20e-auto" and (ROOT / "z20e-cancel-test").exists():
        raise RuntimeError("z20e cancelled before reboot")
    if variant == "var53c37z20d-auto" and (ROOT / "z20d-cancel-test").exists():
        raise RuntimeError("z20d cancelled before reboot")
    if variant == "var53c37z20c-auto" and (ROOT / "z20c-cancel-test").exists():
        raise RuntimeError("z20c cancelled before reboot")
    if variant == "var53c37z20b-auto" and (ROOT / "z20b-cancel-test").exists():
        raise RuntimeError("z20b cancelled before reboot")
    if variant == "var53c37z20a9-auto" and (ROOT / "z20a9-cancel-test").exists():
        raise RuntimeError("z20a9 cancelled before reboot")
    if variant == "var53c37z20a8-auto" and (ROOT / "z20a8-cancel-test").exists():
        raise RuntimeError("z20a8 cancelled before reboot")
    if variant == "var53c37z20a7-auto" and (ROOT / "z20a7-cancel-test").exists():
        raise RuntimeError("z20a7 cancelled before reboot")
    if variant == "var53c37z20a6r1-auto" and (ROOT / "z20a6r1-cancel-test").exists():
        raise RuntimeError("z20a6r1 cancelled before reboot")
    if variant == "var53c37z20a5-auto" and (ROOT / "z20a5-cancel-test").exists():
        raise RuntimeError("z20a5 cancelled before reboot")
    adb("reboot", "bootloader")
    for _ in range(30):
        time.sleep(2)
        if subprocess.check_output([driver["FB"], "devices"], timeout=10, text=True).split() == [SERIAL, "fastboot"]:
            if startup:
                failure = None
                try:
                    driver["run_ram"](name, image, payload, seconds, startup=startup, reconnect=True)
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                    failure = exc
                    print("Startup failed, checking recovery:", exc, flush=True)
                    try:
                        recover_startup(name)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                        print("Recovery attempt failed:", error, flush=True)
                for _ in range(60):
                    time.sleep(2)
                    try:
                        if adb("get-state") == "device" and adb("shell", "getprop sys.boot_completed") == "1":
                            if adb("shell", "getprop ro.product.device") != "manet":
                                raise RuntimeError("Unexpected Android device")
                            slot = adb("shell", "getprop ro.boot.slot_suffix")
                            if slot != "_a":
                                raise RuntimeError("Android slot changed")
                            print("Android restored on", slot, flush=True)
                            if failure is not None:
                                raise RuntimeError("Startup failed before Android recovery") from failure
                            return
                    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                        continue
                raise RuntimeError("Android recovery not verified")
            driver["run_ram"](name, image, payload, seconds, reconnect=variant in ("var52r-guard", "var52s-hfi", "var52t-loop", "var52u-gbif", "var52w-timed", "var52y-pll", "var52z-xo", "var53a-clock", "var53b1-platform", "var53b2-platform", "var53b3-fault", "var53b4-fields", "var53b5-format", "var53b5a-format", "var53b5b-restore", "var53b5c-disabled", "var53b5d-tcm", "var53b5e-empty", "var53b5f-gmu", "var53b5g-start", "var53b5h-hfi", "var53b5i-tables", "var53b5j-core", "var53b5k-core", "var53b5l-snapshot", "var53b5m-fixed", "var53b5n-sleepdiag", "var53b5o-clearfirst", "var53b5p-idlediag", "var53b5q-ifpc", "var53b5r-tcsdiag", "var53b5s-rscdiag", "var53b5t-firstboot", "var53b5u-start", "var53b5v-gx", "var53b5w-oob", "var53b5x-rbbm", "var53b5y-gxmap", "var53b5z-gxcheck", "var53c-cp", "var53c1-direct", "var53c2-a2d", "var53c3-linear", "var53c4-pixel", "var53c5-state", "var53c6-rb", "var53c6a-ccu", "var53c7-clean", "var53c8-bus", "var53c9-cold", "var53c9a-zap", "var53c10-rect", "var53c11-bgra", "var53c12-swap", "var53c13-async", "var53c14-ring", "var53c14a-split", "var53c15-sleep", "var53c15a-cycle", "var53c16-restart", "var53c16a-restart", "var53c17-stop", "var53c17a-stop", "var53c17b-stop", "var53c18-rebind", "var53c19-service", "var53c20-worker", "var53c21-layer", "var53c22-pair", "var53c22a-pair", "var53c22b-pair", "var53c22c-pair", "var53c22d-pair", "var53c23-reuse", "var53c24-stream", "var53c24a-warm", "var53c24b-size", "var53c25-loop", "var53c25a-bbd", "var53c25b-late", "var53c25c-late", "var53c26a-fifo", "var53c26b-grid", "var53c27-link", "var53c28-scale", "var53c29-tiles", "var53c29a-band", "var53c30-wide", "var53c31-reuse", "var53c31a-fast", "var53c32-four", "var53c32a-early", "var53c33-pipe", "var53c33a-match", "var53c34-order", "var53c34a-chunks", "var53c35-motion", "var53c35a-drag", "var53c35b-linkdrag", "var53c35c-touch", "var53c36-hid", "var53c36a-reader", "var53c37-batch", "var53c37a-gate", "var53c37a-auto", "var53c37b-auto", "var53c37c-auto", "var53c37d-auto", "var53c37e-auto", "var53c37f-auto", "var53c37f1-auto", "var53c37g-auto", "var53c37g1-auto", "var53c37h-auto", "var53c37i-auto", "var53c37j-auto", "var53c37j1-auto", "var53c37k-auto", "var53c37k1-auto", "var53c37k2-auto", "var53c37k3-auto", "var53c37l-auto", "var53c37l1-auto", "var53c37l2-auto", "var53c37l3-auto", "var53c37l4-auto", "var53c37l5-auto", "var53c37l6-auto", "var53c37l7-auto","var53c37m-auto","var53c37n-auto","var53c37n1-auto","var53c37n2-auto","var53c37n3-auto","var53c37n4-auto","var53c37o-auto","var53c37o1-auto","var53c37p-auto","var53c37q-auto","var53c37r-auto","var53c37r1-auto","var53c37s-auto","var53c37s6-auto","var53c37t-auto","var53c37t1-auto","var53c37u-auto","var53c37v-auto","var53c37w-auto","var53c37w1-auto","var53c37x-auto","var53c37x1-auto","var53c37x2-auto","var53c37z-auto","var53c37z1-auto","var53c37z2-auto","var53c37z2a-auto","var53c37z2b-auto","var53c37z3-auto","var53c37z3a-auto"))
            return
    raise RuntimeError("Bootloader not found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=PROFILES)
    menus = parser.add_mutually_exclusive_group()
    menus.add_argument("--startup", action="store_true",
                        help="Verify optional Startup RAM1 and APFS offline unless an action is specified")
    menus.add_argument("--startup-fv", dest="startup", action="store_const", const="fv",
                       help="Select RAM2a with the Startup driver in the temporary firmware volume")
    menus.add_argument("--startup-keys896", dest="startup", action="store_const", const="fv896",
                       help="Select RAM2c with the manet 896-channel arbiter profile")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--run", action="store_true", help="RAM boot and run the automated profile")
    actions.add_argument("--stage-only", action="store_true",
                         help="Send the pair to an already running Startup menu and wait for selection")
    parser.add_argument("--suffix", choices=["a", "b", "c"], default="")
    parser.add_argument("--allow-awake", action="store_true",
                        help="Phone confirmed idle even with screen on for the Startup test")
    args = parser.parse_args()
    if args.stage_only and not args.startup:
        parser.error("--stage-only requires a Startup profile")
    payload = build(args.variant)
    if args.run or args.startup:
        run(args.variant, payload, args.suffix, startup=args.startup, stage_only=args.stage_only,
            verify_only=not (args.run or args.stage_only), allow_awake=args.allow_awake)
