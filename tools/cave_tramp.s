// Substitutes libobjc's dlsym wrapper so the block trampolines come from the
// shared cache itself instead of /usr/lib/libobjc-trampolines.dylib.
//
// On entry: x0 = slot to fill, x1 = dlopen handle, x2 = requested name.
// On exit: x0 = slot, and [slot] holds the pointer libobjc asked for.
//
// The template stubs are the eight bytes [impl, start): load the block's own
// invoke pointer and branch to it, which is all a trampoline has to do.

	.text
	.globl	_cave

_cave:
	ldrb	w9, [x2, #20]		// 'I' in ...TrampolineImpl, 'S' in ...Start
	adr	x10, impl
	cmp	w9, #0x53
	b.ne	1f
	adr	x10, start
1:	str	x10, [x0]
	ret

impl:
	ldr	x8, [x0, #0x10]
	br	x8

start:
	nop				// patched into a branch to the continuation
