from pathlib import Path
import unittest
from manet_gpu_log import report, series


class GpuLogTests(unittest.TestCase):
    def test_var52z_capture(self):
        from manet_gpu_rails import compare, ROOT, rail_tables
        raw = self.capture("var52z-xo")
        rows = list(report(raw))
        self.assertIn("XO update returned clear and configuration restored=True", rows)
        self.assertIn("UPDATE high observed HUB=False GMU=False", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)
        self.assertLess(raw.index("manet-gpu: pool end"), raw.index("loader_return_after expired"))
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)
        self.assertEqual(rail_tables(raw)["mxc.lvl"][-2],432)
        audit = list(compare(raw,(ROOT/"dump/manet.dts").read_text(encoding="utf8")))
        self.assertIn("  mx.lvl reference floor=56, first matching index=2 level=64", audit)
        self.assertIn("  mx.lvl reference floor=192, first matching index=4 level=192", audit)
    def test_xo_update(self):
        from manet_gpu_log import update_report
        data = ("manet-gpu: CB2 control=0\nmanet-gpu: update begin off=0x93ec\n"
                "manet-gpu: update off=0x93ec polls=0 final=0x2 unchanged=1\n"
                "manet-gpu: update begin off=0x9318\n"
                "manet-gpu: update off=0x9318 polls=2 final=0x2 unchanged=1\n"
                "manet-gpu: pll begin pass=1\n")
        self.assertIn("UPDATE high observed HUB=False GMU=True",list(update_report(data*2,True)))
        for bad in ("polls=501","polls=2 extra","bad"):
            self.assertIn("XO update returned clear and configuration restored=False",
                          list(update_report(data.replace("polls=2",bad),True)))

    def test_var52y_capture(self):
        raw = self.capture("var52y-pll")
        rows = list(report(raw))
        self.assertIn("PLL1 and root snapshots identical=True", rows)
        self.assertIn("PLL1 Ace5 initial mask checks=True lock_bit=0 rail votes unverified", rows)
        self.assertIn("GBIF timed pre-request baseline verified=True", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)
        self.assertLess(raw.index("manet-gpu: pool end"), raw.index("loader_return_after expired"))
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)

    def test_pll_snapshot(self):
        raw = self.capture("var52w-timed")
        for i,token in enumerate(("manet-gpu: SMMU IDR2=", "manet-gpu: XO ready=")):
            block = [f"manet-gpu: pll begin pass={i}"]
            for off in [0x1000,0x1004,*range(0x1010,0x103c,4),0x9318,0x931c,0x93ec,0x93f0,0x942c]:
                block.append(f"manet-gpu: pll pass={i} off={off:#x} value=0")
            block.append(f"manet-gpu: pll end pass={i} changed=0 writes=0")
            raw=raw.replace(token,"\n".join(block)+"\n"+token)
        label="PLL1 and root snapshots identical="
        self.assertIn(label+"True",list(report(raw)))
        for bad in ("0x4","0xffffffff","?"):
            self.assertIn(label+"False",list(report(raw.replace("pass=1 off=0x1000 value=0",
                                                                "pass=1 off=0x1000 value="+bad))))

    def test_var52w_capture(self):
        raw = self.capture("var52w-timed")
        rows = list(report(raw))
        self.assertIn("GBIF timed pre-request baseline verified=True", rows)
        self.assertIn("GBIF AO span ticks=434706 nominal_us=22640.9", rows)
        self.assertIn("GBIF client request=0 ack=1 other_halt_bits=0x8", rows)
        self.assertIn("GBIF bit 1 request=0 ack=1", rows)
        self.assertIn("GBIF read-only pair stable=True, hardware drain unverified", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)
        self.assertLess(raw.index("manet-gpu: pool end"), raw.index("loader_return_after expired"))
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)

    def test_timed_gbif(self):
        raw = self.capture("var52u-gbif")
        lines = [f"manet-gpu: bus sample={i} ticks={38400*i} halt=0x8 ack=0x3\n"
                 for i in range(11)]
        token = "manet-gpu: checkpoint pass=1 streams=24"
        for sample in (lines, lines[:-1], lines[::-1], lines+[lines[0].replace("0x3","0x2")],
                       [v.replace("384000","370000") for v in lines],
                       [v.replace("38400 ","0 ") for v in lines]):
            data = raw.replace(token, "".join(sample)+token)
            self.assertIn(f"GBIF timed pre-request baseline verified={sample==lines}", list(report(data)))

    def test_var52u_capture(self):
        raw = self.capture("var52u-gbif")
        rows = list(report(raw))
        self.assertIn("manet-gpu: GBIF halt=0x8 ack=0x3 halt2=0x8 ack2=0x3 writes=0", rows)
        self.assertIn("GBIF bit 1 request=0 ack=1", rows)
        self.assertIn("GBIF ACK bit 1 already set before request, reject level-only drain", rows)
        self.assertIn("GBIF read-only pair stable=True, hardware drain unverified", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)
        self.assertLess(raw.index("manet-gpu: pool end"), raw.index("loader_return_after expired"))
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)

    def test_gbif_capture_order(self):
        raw = self.capture("var52t-loop")
        start = "manet-gpu: GBIF begin read-only\n"
        row = "manet-gpu: GBIF halt=0 ack=0 halt2=0 ack2=0 writes=0\n"
        next_pass = "manet-gpu: checkpoint pass=1 streams=24"
        good = raw.replace(next_pass, start+row+next_pass)
        verdict = "GBIF read-only pair stable={}, hardware drain unverified"
        self.assertIn(verdict.format(True), list(report(good*2)))
        for other in (start+row+raw, good.replace(row,""), good.replace("ack2=0","ack2=0x2"),
                      good+row.replace("ack=0 ","ack=0x2 "), good.replace("writes=0","writes=1"),
                      good.replace("halt=0 ","halt=0xffffffff ").replace("halt2=0 ","halt2=0xffffffff "),
                      good.replace("full=255","full=254")):
            self.assertIn(verdict.format(False), list(report(other)))

    def test_var52t_capture(self):
        raw = self.capture("var52t-loop")
        rows = list(report(raw))
        self.assertIn("CPU-only HFI loopback verified=True", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)
        self.assertLess(raw.index("manet-gpu: pool end"), raw.index("loader_return_after expired"))
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)

    def test_loop_model(self):
        base = self.capture("var52s-hfi")
        line = "manet-gpu: loop cpu=1 wrap=1 full=255 ack=2 restored=1 published=0\n"
        label = "CPU-only HFI loopback verified="
        sample = base.replace("manet-gpu: pool begin", line+"manet-gpu: pool begin")
        self.assertIn(label+"True", list(report(sample)))
        for other in (line+base, sample.replace("ack=2 restored", "ack=1 restored"),
                      sample+line.replace("cpu=1", "cpu=0"),
                      sample.replace("queues=17", "queues=3")):
            self.assertIn(label+"False", list(report(other)))

    def test_var52s_capture(self):
        raw = self.capture("var52s-hfi")
        rows = list(report(raw))
        self.assertIn("Private HFI layout stable and unpublished=True", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)
        self.assertLess(raw.index("manet-gpu: HFI queues="), raw.index("loader_return_after expired"))
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)

    def test_private_hfi_order(self):
        base = self.capture("var52r-guard", "a")
        line = "manet-gpu: HFI queues=17 offset=848 bytes=73728 stable=1 published=0\n"
        label = "Private HFI layout stable and unpublished="
        sample = base.replace("manet-gpu: pool returned", line+"manet-gpu: pool returned")
        self.assertIn(label+"True", list(report(sample)))
        for other in (line+base, sample.replace("queues=17", "queues=3"),
                      sample+line.replace("published=0", "published=1"),
                      sample.replace("faults=0 passes", "faults=1 passes")):
            self.assertIn(label+"False", list(report(other)))

    def test_var52r_retry(self):
        raw = self.capture("var52r-guard", "a")
        self.assertLess(raw.index("loader_return_after expired"), raw.index("panic(cpu"))
        self.assertIn("return_panic: the panic that was asked for", raw)
        rows = list(report(raw))
        self.assertIn("Cache maintenance and read-only fault polling verified=True", rows)
        self.assertIn("Private pool stable across read-only probe and released=True", rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)", rows)

    def test_var52q_capture(self):
        rows=list(report(self.capture("var52q-pool")))
        self.assertIn("Private pool stable across read-only probe and released=True",rows)
        self.assertIn("CB2 disabled and stable, TTBR fields nonzero, ownership unknown",rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)",rows)

    def test_pool_log(self):
        base=self.capture("var52o-fields")
        begin="manet-gpu: pool begin live=17 pages=48 denied=127\n"
        end=("manet-gpu: pool returned live=17 stable=1 published=0\n"
             "manet-gpu: pool end released=17 retained=0 hold=0\n"
             "manet-gpu: map status=pass alloc=17 pages16=48 mapped=138 checked=138 descriptors=143 freed=17\n")
        data=begin+base.replace("manet-gpu: map status=", "old status=")+"\n"+end
        verdict="Private pool stable across read-only probe and released="
        self.assertIn(verdict+"True",list(report(data*2)))
        guard=data.replace(begin,begin+"manet-gpu: cache regions=14 pages4=144 root_last=1\n").replace(
            end,"manet-gpu: guard global=8 bank=4 faults=0 passes=2 stable=1\n"
                "manet-gpu: guard local=1 lease=0 irq=0 drain=unavailable publish=0\n"+end)
        result="Cache maintenance and read-only fault polling verified="
        self.assertIn(result+"True",list(report(guard*2)))
        for field in ("pages4=144","bank=4","faults=0","publish=0","lease=0","drain=unavailable"):
            self.assertIn(result+"False",list(report(guard+guard.replace(field,"unexpected"))))
        for bad in (data.replace("denied=127","denied=126"),data.replace("stable=1","stable=0"),
                    data.replace("hold=0","hold=1"),data.replace("published=0","published=1"),
                    data+end.replace("released=17","released=0"),end+data,data[:-140]):
            self.assertIn(verdict+"False",list(report(bad)))

    def test_var52o_capture(self):
        rows=list(report(self.capture("var52o-fields")))
        for i in (0,1):
            self.assertIn(f"TTBR{i} nonzero groups=11:0,35:12,47:36,63:48",rows)
        self.assertIn("CB2 type=0 VA64=0 matches proposed stage-1 mode=False",rows)
        self.assertIn("GMU reset, clocks, private firmware and stable probe verified=True",rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)",rows)

    def test_ttbr_classification(self):
        base = self.capture("var52n2-check")
        fields = "manet-gpu: fields type=0 va64=0 ttbr0_groups=6 ttbr1_groups=8\n"
        rows = list(report(base+fields*2))
        self.assertIn("GMU reset, clocks, private firmware and stable probe verified=True",rows)
        self.assertIn("TTBR0 nonzero groups=35:12,47:36",rows)
        self.assertIn("TTBR1 nonzero groups=63:48",rows)
        self.assertIn("TTBR groups are raw bit ranges only, no stage-1 ASID or address inferred",rows)
        for bad in (fields+fields.replace("=6","=7"),fields.replace("type=0","type=1"),
                    fields.replace("=6","=16"),fields.replace("=6","=0").replace("=8","=0")):
            self.assertIn("TTBR classification inconsistent",list(report(base+bad)))
            self.assertIn("GMU reset, clocks, private firmware and stable probe verified=False",list(report(base+bad)))

    def test_var52n2_nonzero_roots(self):
        rows=list(report(self.capture("var52n2-check")))
        self.assertEqual(sum("checkpoint pass=" in r for r in rows),4)
        self.assertIn("CB2 disabled and stable, TTBR fields nonzero, ownership unknown",rows)
        self.assertIn("software map audit passed=True",rows)
        self.assertIn("GMU RAM audit passed=True",rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)",rows)

    def test_var52n_interrupted(self):
        rows=list(report(self.capture("var52n-cb2")))
        self.assertIn("CB2 probe incomplete, context state unknown",rows)
        self.assertTrue(any("Unhandled implementation specific error" in r for r in rows))
        self.assertNotIn("software map audit passed=True",rows)
        self.assertIn("Read-only and private RAM checks passed=False (ownership unverified)",rows)

    def test_cb2_preflight(self):
        base=self.capture("var52m-smmu")
        cb=("manet-gpu: CB2 control=0 cbar=0 cba2r=0 roots_zero=1 changed=0 fsr=0 global=0 reset=1\n"
            "manet-gpu: private RX=19 RW_XN=119 published=0\n")
        success="Read-only and private RAM checks passed=True (ownership unverified)"
        self.assertIn(success,list(report(base+cb*2)))
        self.assertNotIn(success,list(report(base+cb+"panic(cpu 0 caller 0): unexpected\n")))
        self.assertNotIn(success,list(report(base+cb+"manet-gpu: checkpoint pass=0 streams=24\n")))
        for field in ("control=0","roots_zero=1","changed=0","fsr=0","global=0","reset=1","published=0"):
            bad=cb.replace(field,field.split("=")[0]+"=9")
            self.assertNotIn(success,list(report(base+cb+bad)))
        self.assertNotIn(success,list(report(base.replace(" a=0x1 b=0"," a=0 b=0")+cb)))
        self.assertNotIn(success,list(report(base.replace("GMU reset=0x1","GMU reset=0")+cb)))
        self.assertNotIn(success,list(report(base.replace("0x290406","0x2f0406")+cb)))
        self.assertNotIn(success,list(report(base+cb+"manet-gpu: CB2 stopped state\n")))

    def test_var52m_capture(self):
        rows = list(report(self.capture("var52m-smmu")))
        for expected in ("SMMU active=0 SID5_matches=[] CB2_routes=[]",
                         "SMMU ArmSmmu4K global policy matches=True",
                         "software map audit passed=True", "GMU RAM audit passed=True",
                         "XO all ready and enable bits restored=True",
                         "CX matches baseline from sample=2 us=110 through last sample"):
            self.assertIn(expected,rows)

    def test_smmu_probe(self):
        head = ("manet-gpu: SMMU IDR0=0x4c017e18 IDR1=0x40000016\n"
                "manet-gpu: SMMU IDR2=0x5511 SCR0=0x2f0406 GFSR=0\n")
        table = "".join(f"manet-gpu: SMMU slot={i} smr=0 s2cr=0x20000\n" for i in range(24))
        end = "manet-gpu: SMMU valid=1 sid5=1 changed=0 endfault=0 reset=1\n"
        live = table.replace("slot=7 smr=0 s2cr=0x20000","slot=7 smr=0x80010004 s2cr=0x2")
        data = head+live+end
        rows = list(report(data*2))
        self.assertIn("SMMU active=1 SID5_matches=[7] CB2_routes=[7]",rows)
        self.assertIn("SMMU ArmSmmu4K global policy matches=True",rows)
        self.assertIn("SMMU ArmSmmu4K global policy matches=False",
                      list(report(data.replace("0x2f0406","0"))))
        for bad in (head+table+end,data+table,data.replace("changed=0","changed=1"),
                    data.replace("reset=1","reset=0"),data.replace("slot=0","slot=1"),
                    data.replace("GFSR=0","GFSR=0x1"),data.replace("0x5511","0")):
            self.assertFalse(any(r.startswith("SMMU stable") for r in report(bad)))

    def test_var52l_capture(self):
        rows = list(report(self.capture("var52l-together")))
        self.assertIn("TCM 540 bytes together verified and restored without retries=True", rows)
        self.assertEqual(sum("together written=" in row for row in rows), 1)

    def test_together(self):
        base = ("manet-gpu: TCM status=stable read=8192 compared=8192 freed=1\n"
                "manet-gpu: TCM bank=0 zero=0 ones=0 diff=0\n"
                "manet-gpu: TCM bank=1 zero=0 ones=0 diff=0\n")
        data = ("manet-gpu: together written=135 matched=135 unchanged=8057 "
                "restored=135 retries=0 checked=8192 diff=0 reset=1\n")
        verdict = "TCM 540 bytes together verified and restored without retries="
        self.assertIn(verdict+"True", list(report((data+base)*2)))
        for field in (data+base).split():
            if "=" in field:
                bad = (data+base).replace(field,field.split("=")[0]+"=9")
                self.assertNotIn(verdict+"True", list(report(bad)))
                self.assertNotIn(verdict+"True", list(report(data+base+bad)))

    def test_var52k_capture(self):
        rows = list(report(self.capture("var52k-blocks")))
        self.assertIn("TCM 540 bytes in three separate trials verified and restored=True", rows)
        self.assertEqual(sum("retries=0 checked=8192 diff=0 reset=1" in r for r in rows), 3)
        self.assertIn("CX matches baseline from sample=2 us=113 through last sample", rows)

    def test_tcm_blocks(self):
        base = ("manet-gpu: TCM status=stable read=8192 compared=8192 freed=1\n"
                "manet-gpu: TCM bank=0 zero=0 ones=0 diff=0\n"
                "manet-gpu: TCM bank=1 zero=0 ones=0 diff=0\n")
        blocks = "".join(f"manet-gpu: block n={i} written={n} matched={n} restored={n} "
                         "retries=0 checked=8192 diff=0 reset=1\n" for i,n in enumerate((10,6,119)))
        verdict = "TCM 540 bytes in three separate trials verified and restored="
        self.assertIn(verdict+"True", list(report((base+blocks)*2)))
        for bad in (blocks[12:], blocks.replace("matched=6","matched=5"),
                    blocks.replace("restored=119","restored=118"), blocks.replace("reset=1","reset=0"),
                    blocks.replace("diff=0","diff=1"), blocks+blocks.replace("retries=0","retries=1")):
            self.assertIn(verdict+"False", list(report(base+bad)))

    def test_var52j_capture(self):
        rows = list(report(self.capture("var52j-word")))
        self.assertIn("TCM two word trials and full restoration verified=True", rows)
        self.assertEqual(sum("tries=1 checked=8192 diff=0 reset=1" in r for r in rows), 2)
        self.assertIn("CX matches baseline from sample=2 us=112 through last sample", rows)

    def test_tcm_words(self):
        base = ("manet-gpu: TCM status=stable read=8192 compared=8192 freed=1\n"
                "manet-gpu: TCM bank=0 zero=0 ones=0 diff=0\n"
                "manet-gpu: TCM bank=1 zero=0 ones=0 diff=0\n")
        first = "manet-gpu: word bank=0 match=1 peer=1 restored=1 tries=1 checked=8192 diff=0 reset=1\n"
        both = first+first.replace("bank=0","bank=1")
        result = "TCM two word trials and full restoration verified="
        self.assertIn(result+"True", list(report((base+both)*2)))
        for bad in (first, both.replace("peer=1","peer=0"), both.replace("diff=0","diff=1"),
                    both.replace("reset=1","reset=0"), both.replace("restored=1","restored=0"),
                    both+"manet-gpu: word skipped baseline\n"):
            self.assertIn(result+"False", list(report(base+bad)))

    def test_var52i_capture(self):
        rows = list(report(self.capture("var52i-tcm")))
        for bank in ("ITCM", "DTCM"):
            self.assertIn(f"{bank} zero_words=0 all_ones_words=0 differences=0", rows)
        self.assertIn("TCM duplicate reads match and backup released=True", rows)
        self.assertIn("CX matches baseline from sample=2 us=112 through last sample", rows)

    def test_tcm_reports(self):
        row = ("manet-gpu: TCM status=stable read=8192 compared=8192 freed=1\n"
               "manet-gpu: TCM bank=0 zero=4096 ones=0 diff=0\n"
               "manet-gpu: TCM bank=1 zero=100 ones=0 diff=0\n")
        rows = list(report(row * 2))
        self.assertIn("TCM duplicate reads match and backup released=True", rows)
        self.assertTrue(any("ITCM uniform" in r for r in rows))
        for key in ("diff=0", "freed=1", "compared=8192"):
            self.assertIn("TCM duplicate reads match and backup released=False",
                          list(report(row.replace(key, key.split("=")[0]+"=2"))))
        self.assertIn("Missing or conflicting TCM records", list(report(row+row.replace("zero=100","zero=1"))))
        self.assertIn("Missing or conflicting TCM records", list(report(row.split("bank=1")[0])))

    def test_var52h_capture(self):
        rows = list(report(self.capture("var52h-stage")))
        self.assertIn("GMU RAM only file=78588 blocks=4 verified=78348 zero_padding=577012", rows)
        self.assertEqual(rows[-1], "GMU RAM audit passed=True")

    def test_stage_report(self):
        row = ("manet-gpu: map status=pass alloc=17 pages16=48 mapped=138 "
               "checked=138 descriptors=143 freed=17\n")
        stage = "manet-gpu: stage file=78588 blocks=4 verified=78348 padding=577012 ram-only\n"
        self.assertIn("GMU RAM audit passed=True", list(report((stage+row)*2)))
        self.assertIn("GMU RAM audit passed=False", list(report(stage+row.replace("freed=17","freed=16"))))
        self.assertIn("GMU RAM audit passed=False", list(report(stage.replace("78348","78347")+row)))
        self.assertIn("conflicting", list(report(stage+stage.replace("78348","1")+row))[-1])
        self.assertIn("Missing", list(report(row.replace("pass","stage")))[-1])

    def test_var52g_capture(self):
        rows = list(report(self.capture("var52g-map")))
        self.assertEqual(rows, [
            "map status=pass allocations=17 freed=17 host_pages=48 KiB=768",
            "software mapped=138 checked=138 descriptors=143",
            "software map audit passed=True"])

    def test_map_report(self):
        row = ("manet-gpu: map status=pass alloc=17 pages16=48 mapped=138 "
               "checked=138 descriptors=143 freed=17\n")
        self.assertIn("passed=True", list(report(row*2))[-1])
        for src, dst in [("pass", "alias"), ("freed=17", "freed=16"), ("checked=138", "checked=1")]:
            other = row.replace(src, dst)
            self.assertIn("passed=False", list(report(other))[-1])
            self.assertIn("conflicting", list(report(row+other))[-1])
        self.assertIn("Incomplete", list(report("manet-gpu: map begin software-only"))[-1])

    def test_series(self):
        raw = "".join(f"manet-gpu: CX sample={i} us={i*10} a=0x1 b={0 if i in (0, 3) else '0x2'}\n"
                      for i in range(11))
        self.assertIn("sample=4 us=40", list(series(raw * 2, "CX", (1, 2)))[-1])
        self.assertIn("differs", list(series(raw, "CX", (1, 0)))[-1])
        self.assertIn("conflicting", list(series(raw + raw.replace("us=10 ", "us=11 "), "CX"))[0])
        self.assertIn("incomplete", list(series(raw[10:], "CX"))[0])
        self.assertIn("counter values=2", list(series(raw.replace("CX", "GMU"), "GMU"))[-1])

    def capture(self, name, suffix=""):
        return (Path(__file__).resolve().parents[1] / "dist" /
                f"xnu-{name}-container-t51{suffix}.log").read_text(encoding="utf8", errors="replace")

    def test_cx_only(self):
        rows = list(report(self.capture("var52b-cx")))
        self.assertIn("CX immediate full GDSCR restored=True xor=0x00000000", rows)
        self.assertIn("CX immediate HW_CTRL xor=0x00000000", rows)

    def test_delayed_restore_on_manet(self):
        rows = list(report(self.capture("var52d-sample")))
        self.assertIn("CX immediate full GDSCR restored=False xor=0x50000000", rows)
        self.assertIn("CX matches baseline from sample=2 us=110 through last sample", rows)
        self.assertIn("GMU samples=11 first_us=1143 last_us=23525", rows)
        self.assertIn("GMU distinct reset values=1 counter values=1", rows)

    def test_clock_restore_is_not_full_power_register_restore(self):
        raw = self.capture("var52c-xo")
        rows = list(report(raw))
        self.assertEqual(rows, list(report(raw * 2)))
        self.assertIn("XO all ready and enable bits restored=True", rows)
        self.assertIn("Generic GMU +0x16220 counter advanced=False", rows)
        self.assertIn("CX power-off acknowledged=True", rows)
        self.assertIn("CX collapse request restored=True", rows)
        self.assertIn("CX immediate full GDSCR restored=False xor=0x50000000", rows)
        self.assertIn("CX immediate HW_CTRL xor=0x0c000100", rows)

    def test_gen791_live_counter(self):
        rows = list(report(self.capture("var52e-ao")))
        self.assertIn("AO elapsed_us=22426 delta=430562 observed_MHz=19.19923", rows)
        self.assertIn("Generic GMU +0x16220 counter advanced=False", rows)
        self.assertIn("CX matches baseline from sample=2 us=111 through last sample", rows)

    def test_missing_samples(self):
        rows = list(report("manet-gpu: XO offset=0x9318 saved=0\n"))
        self.assertIn("Missing or conflicting GMU samples", rows)
        self.assertIn("Incomplete or conflicting snapshot", rows)

    def test_opclock_report(self):
        from manet_gpu_log import opclock_report
        sample = (
            "manet-gpu: CB2 control=0x3ddb671e cbar=0 cba2r=0 roots_zero=0 changed=0 fsr=0 global=0 reset=1\n"
            "manet-gpu: clock rail policy=keep-bootloader rpmh_writes=0 reason=drv3-unreadable\n"
            "manet-gpu: clock begin vote=0xe0257f pll_mode=0x100 gmu_cfg=0 hub_cfg=0\n"
            "manet-gpu: clock pll1 locked=1 polls=3 mode=0x80000104 opmode=0x1\n"
            "manet-gpu: clock gcc saved=0xe0257f active=0xe0a57f ok=1\n"
            "manet-gpu: clock root=hub-on target=0x505 cmd=0x2 cfg=0x505 polls=0 ok=1\n"
            "manet-gpu: clock root=gmu-on target=0x303 cmd=0x2 cfg=0x303 polls=0 ok=1\n"
            "manet-gpu: clock active pll=0x80000105 gmu_cfg=0x303 gmu_cmd=0x2 hub_cfg=0x505 hub_cmd=0x2 vote=0xe0a57f ao_delta=19200 ok=1\n"
            "manet-gpu: clock root=gmu-off target=0 cmd=0x2 cfg=0 polls=0 ok=1\n"
            "manet-gpu: clock root=hub-off target=0 cmd=0x2 cfg=0 polls=0 ok=1\n"
            "manet-gpu: clock end active_ok=1 gmu_rest=1 hub_rest=1 pll_mismatch=0 vote_ok=1 retained=0 safe=1\n"
            "manet-gpu: pll begin pass=1\n"
        )
        rows = list(opclock_report(sample * 2, True))
        self.assertIn("Low-gear clock switch (PLL1 520 / HUB 200 / GMU 260) and full restore=True", rows)
        bad_retained = sample.replace("retained=0 safe=1", "retained=1 safe=0")
        self.assertIn("Low-gear clock switch (PLL1 520 / HUB 200 / GMU 260) and full restore=False",
                      list(opclock_report(bad_retained, True)))
        bad_mismatch = sample.replace("pll_mismatch=0", "pll_mismatch=0x4")
        self.assertIn("Low-gear clock switch (PLL1 520 / HUB 200 / GMU 260) and full restore=False",
                      list(opclock_report(bad_mismatch, True)))
        bad_prior = list(opclock_report(sample, False))
        self.assertIn("Low-gear clock switch (PLL1 520 / HUB 200 / GMU 260) and full restore=False", bad_prior)
