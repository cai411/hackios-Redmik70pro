// Substitutes libobjc's dlsym wrapper. If the dlopen handle really is the
// Mach-O header of /usr/lib/libobjc-trampolines.dylib, hand back addresses
// inside that image (real __TEXT section, real slide); otherwise fall back to
// the in-cache stubs.
//
// On entry: x0 = slot to fill, x1 = dlopen handle, x2 = requested name.

	.text
	.globl	_cave

_cave:
	ldr	w11, [x1]			// expect MH_MAGIC_64 at the handle
	mov	w12, #0xface
	movk	w12, #0xfeed, lsl #16
	cmp	w11, w12
	b.ne	fallback

	ldrb	w9, [x2, #20]			// 'I' in ...Impl, 'S' in ...Start
	add	x10, x1, #0x4, lsl #12		// handle + 0x4000 -> Impl
	cmp	w9, #0x53
	b.ne	store
	add	x10, x1, #0x8, lsl #12		// handle + 0x8000 -> Start
	b	store

fallback:
	ldrb	w9, [x2, #20]
	adr	x10, impl
	cmp	w9, #0x53
	b.ne	store
	adr	x10, start
store:
	str	x10, [x0]
	ret

impl:
	ldr	x8, [x0, #0x10]
	br	x8

start:
	nop					// patched into a branch to the continuation
