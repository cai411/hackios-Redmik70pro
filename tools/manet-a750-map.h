/* var52g. Private software tables only. No I/O mappings or hardware publication. */
#ifndef MANET_MAP_HOST
#include <mach/vm_param.h>
#include <vm/vm_kern.h>
#include <vm/vm_kern_xnu.h>
#include "kernel.h"
#endif

/* var52f rounded windows, in 4 KiB units. Slots 8..13 are tables, 14..15
 * back the physical-page index and leaf directory, 16 models a TCM backup. */
static const uint32_t manet_va[] = {
	0x4000, 0x100000, 0x200000, 0x300000,
	0x60000000, 0x60001000, 0x60002000, 0x60020000
};
static const unsigned manet_units[] = {19,27,19,37,1,1,16,18, 1,1,1,1,1,1, 4,4,8};
#ifdef MANET_STAGE_TEST
#include "manet_a750_stage.h"
#endif
#ifdef MANET_RESOURCE_TEST
#include "manet-a750-resources.h"
#endif
#ifdef MANET_HFI_PRIVATE
#if !defined(MANET_GUARD_TEST) || !defined(MANET_STAGE_TEST) || !defined(MANET_RESOURCE_TEST)
#error "Private HFI requires guard, staging and resource checks"
#endif
#include "manet-a750-hfi.h"
#ifdef MANET_LOOP_TEST
#include "manet-a750-loop.h"
#endif
#endif

static void
#ifdef MANET_SMMU_PROBE
manet_private_map_init(void)
#else
manet_a750_init(void)
#endif
{
	uint32_t enabled = 0, seconds = 0;
	if (!PE_parse_boot_argn("manet_map", &enabled, sizeof(enabled)) || enabled != 1 ||
	    strcmp(hakios_board()->name, "manet") || PAGE_SIZE != 16384 ||
	    !PE_parse_boot_argn("loader_return_after", &seconds, sizeof(seconds)) ||
	    !seconds || seconds > 120) return;

#ifdef MANET_RESOURCE_TEST
#ifdef MANET_GUARD_TEST
	if (!manet_claim_probe()) {
		hakios_say("manet-gpu: pool busy\n");
		return;
	}
#endif
	if (manet_pool.visibility!=MANET_EMPTY || manet_pool.count) {
#ifdef MANET_GUARD_TEST
		manet_drop_probe();
#endif
		hakios_say("manet-gpu: pool busy\n");
		return;
	}
	manet_pool.visibility=MANET_PRIVATE;
	vm_offset_t *mem=manet_pool.mem;
#else
	vm_offset_t mem[17] = {0};
#endif
	uint64_t phys[48];
	unsigned n = 0, np = 0, entries = 0, checked = 0, links = 0, released = 0;
	const char *status = "alloc";
	hakios_say("manet-gpu: map begin software-only\n");
	for (unsigned i = 0; i < 17; ++i) {
		vm_size_t size = round_page(manet_units[i] * 4096u);
		if (kmem_alloc(kernel_map, &mem[i], size, KMA_KOBJECT | KMA_ZERO | KMA_DATA,
		    VM_KERN_MEMORY_IOKIT) != KERN_SUCCESS) goto cleanup;
		n++;
#ifdef MANET_RESOURCE_TEST
		manet_pool.count=n;
#endif
		for (vm_size_t j = 0; j < size; j += PAGE_SIZE) {
			uint64_t pa = kvtophys(mem[i]+j);
			if (!pa || (pa & 16383) || (pa >> 36) || np >= 48) {
				status = "pa-range";
				goto cleanup;
			}
			for (unsigned k = 0; k < np; ++k) {
				if (phys[k] == pa) {
					status = "alias";
					goto cleanup;
				}
			}
			phys[np++] = pa;
		}
	}
	status = "layout";
	if (np != 48) goto cleanup;
	uint64_t *pages = (uint64_t *)mem[14];
	uint64_t **leaves = (uint64_t **)mem[15];
	uint64_t *root = (uint64_t *)mem[8];
	unsigned next = 11;
	for (unsigned i = 0; i < 2; i++) root[i] = kvtophys(mem[9+i]) | 3;
	for (unsigned i = 0; i < 8; i++) {
		for (unsigned j = 0; j < manet_units[i]; j++) {
			uint32_t va = manet_va[i] + j*4096;
			unsigned group = va >> 21;
			if (va >> 31 || entries >= 138) goto cleanup;
			if (!leaves[group]) {
				if (next >= 14) goto cleanup;
				uint64_t *mid = (uint64_t *)mem[9+(va>>30)];
				mid[group & 511] = kvtophys(mem[next]) | 3;
				leaves[group] = (uint64_t *)mem[next++];
			}
			uint64_t *pte = &leaves[group][(va>>12)&511];
			vm_offset_t addr = mem[i]+j*4096;
			uint64_t pa = kvtophys(addr);
			if (*pte || pa != kvtophys(mem[i]+(j/4)*PAGE_SIZE)+(j%4)*4096u) goto cleanup;
			pages[entries++] = pa;
			*pte = pa | (i<4 ? 0xe07u : 0xe03u);
#ifdef MANET_CB2_RO
			/* Private model: RX for the external firmware, RW/XN elsewhere. */
			*pte |= i==0 ? (1ULL<<7) : (3ULL<<53);
#endif
			volatile uint32_t *words = (volatile uint32_t *)addr;
			words[0] = va;
			words[1023] = ~va;
		}
	}
	status = "walk";
	/* Independent traversal. Resolve descriptors only against owned table pages. */
	for (unsigned i = 0; i < 8; ++i) {
		for (unsigned j = 0; j < manet_units[i]; ++j) {
			uint32_t va = manet_va[i]+j*4096;
			uint64_t *table = root;
			for (unsigned shift = 30; shift > 12; shift -= 9) {
				uint64_t desc = table[(va>>shift)&511];
				unsigned t = shift==30 ? 9 : 11;
				unsigned end = shift==30 ? 11 : 14;
				while (t<end && desc != (kvtophys(mem[t])|3)) t++;
				if (t==end) goto cleanup;
				table = (uint64_t *)mem[t];
			}
			uint64_t desc = table[(va>>12)&511];
			volatile uint32_t *words = (volatile uint32_t *)(mem[i]+j*4096);
			uint64_t expected=pages[checked] | (va<0x1000000 ? 0xe07 : 0xe03);
#ifdef MANET_CB2_RO
			expected |= checked<19 ? 0x80ULL : 0x60000000000000ULL;
#endif
			if (desc != expected ||
			    words[0] != va || words[1023] != ~va) goto cleanup;
#ifdef MANET_STAGE_TEST
			words[0] = words[1023] = 0;
#endif
			checked++;
		}
	}
	for (unsigned i=8; i<14; ++i) {
		for (unsigned j=0; j<512; ++j) links += ((uint64_t *)mem[i])[j] != 0;
	}
	if (entries == 138 && checked == entries && links == 143 && next == 14) {
#ifdef MANET_STAGE_TEST
		status = "stage";
		if (!manet_stage_gmu(mem, manet_gmu_file, sizeof(manet_gmu_file))) goto cleanup;
#if defined(MANET_MAP_HOST) && defined(MANET_COMPARE_4K)
		compare_4k(mem);
#endif
#ifdef MANET_CB2_RO
		hakios_say("manet-gpu: private RX=19 RW_XN=119 published=0\n");
#endif
#endif
#ifdef MANET_RESOURCE_TEST
#ifdef MANET_HFI_PRIVATE
		status="hfi-init";
		if (!manet_hfi_prepare((uint32_t *)mem[7],manet_va[7],manet_units[7])) goto cleanup;
#ifdef MANET_LOOP_TEST
		status="loop";
		if (!manet_loop_test((volatile uint32_t *)mem[7])) goto cleanup;
		hakios_say("manet-gpu: loop cpu=1 wrap=1 full=255 ack=2 restored=1 published=0\n");
#endif
#endif
		status="pool";
		uint64_t before=0,after=0;
		if (!manet_check_pages(&manet_pool,phys,&before)) goto cleanup;
		/* Exercise policy only. Never grant a lease or publish a table. */
		unsigned denied=0;
		for (unsigned bits=0;bits<MANET_ALL_PROOFS;bits++)
			denied+=!manet_releasable(MANET_REVOKED,bits);
		if (denied!=127 || manet_releasable(MANET_EXPOSED,MANET_ALL_PROOFS) ||
		    !manet_releasable(MANET_REVOKED,MANET_ALL_PROOFS)) goto cleanup;
		hakios_say("manet-gpu: pool begin live=%u pages=%u denied=%u\n",n,np,denied);
#ifdef MANET_GUARD_TEST
		status="cache";
		if (!manet_flush_private(&manet_pool)) goto cleanup;
#endif
		manet_resource_probe();
#ifdef MANET_GUARD_TEST
		status="guard";
		hakios_say("manet-gpu: guard global=%u bank=%u faults=%#x passes=%u stable=%u\n",
		    manet_guard.global_reads,manet_guard.bank_reads,
		    manet_guard.global_fault|manet_guard.bank_fault,manet_guard.passes,(unsigned)manet_guard.stable);
		if (manet_guard.global_fault || manet_guard.bank_fault || !manet_guard.stable ||
		    manet_guard.passes!=2 || manet_guard.global_reads!=8 || manet_guard.bank_reads!=4) goto cleanup;
		if (manet_wait_drain(NULL,NULL,8)!=MANET_UNAVAILABLE) goto cleanup;
		hakios_say("manet-gpu: guard local=1 lease=0 irq=0 drain=unavailable publish=0\n");
		status="pool";
#endif
#ifdef MANET_HFI_PRIVATE
		status="hfi-check";
		if (!manet_hfi_valid((const volatile uint32_t *)mem[7])) goto cleanup;
		hakios_say("manet-gpu: HFI queues=17 offset=848 bytes=73728 stable=1 published=0\n");
		status="pool";
#endif
		if (!manet_check_pages(&manet_pool,phys,&after) || before!=after) goto cleanup;
		hakios_say("manet-gpu: pool returned live=%u stable=1 published=0\n",manet_pool.count);
#endif
		status = "pass";
	}
cleanup:
#ifdef MANET_RESOURCE_TEST
	released=manet_release_pool(&manet_pool);
	hakios_say("manet-gpu: pool end released=%u retained=%u hold=%u\n",
	    released,manet_pool.count,(unsigned)(manet_pool.visibility==MANET_HOLD));
#ifdef MANET_GUARD_TEST
	manet_drop_probe();
#endif
#else
	for (unsigned i=n; i; --i) {
		kmem_free(kernel_map, mem[i-1], round_page(manet_units[i-1]*4096u));
		released++;
	}
#endif
	hakios_say("manet-gpu: map status=%s alloc=%u pages16=%u mapped=%u checked=%u descriptors=%u freed=%u\n",
	    status, n, np, entries, checked, links, released);
}
