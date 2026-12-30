// Register-transparent dump at the libobjc trampoline pool consumer.
//
// Saves every general register, writes the register block and the pool header
// to the console, restores everything, then performs the instruction the site
// replaced (ldr x8, [x16, #0x10]) and returns to the continuation.

	.text
	.globl	_cave

_cave:
	sub	sp, sp, #0x120
	stp	x0, x1, [sp, #0x00]
	stp	x2, x3, [sp, #0x10]
	stp	x4, x5, [sp, #0x20]
	stp	x6, x7, [sp, #0x30]
	stp	x8, x9, [sp, #0x40]
	stp	x10, x11, [sp, #0x50]
	stp	x12, x13, [sp, #0x60]
	stp	x14, x15, [sp, #0x70]
	stp	x16, x17, [sp, #0x80]
	stp	x18, x19, [sp, #0x90]
	stp	x20, x21, [sp, #0xa0]
	stp	x22, x23, [sp, #0xb0]
	stp	x24, x25, [sp, #0xc0]
	stp	x26, x27, [sp, #0xd0]
	stp	x28, x29, [sp, #0xe0]
	str	x30, [sp, #0xf0]
	mrs	x9, nzcv
	str	x9, [sp, #0xf8]

	mov	x0, #0x5		// open
	adr	x1, consolepath
	mov	x2, #0x601
	mov	x16, #0x5
	svc	#0x80
	cmp	x0, #0
	b.ge	1f
	mov	x0, #0x2
1:	mov	x19, x0

	mov	x0, x19
	adr	x1, mark
	mov	x2, #8
	mov	x16, #0x4
	svc	#0x80

	mov	x0, x19
	mov	x1, sp
	mov	x2, #0x100
	mov	x16, #0x4
	svc	#0x80

	ldr	x9, [sp, #0xa0]		// saved x20 = pool
	cbz	x9, 2f
	mov	x0, x19
	mov	x1, x9
	mov	x2, #0x40
	mov	x16, #0x4
	svc	#0x80
2:
	mov	x0, x19
	adr	x1, markend
	mov	x2, #7
	mov	x16, #0x4
	svc	#0x80

	mov	x0, x19
	mov	x16, #0x6		// close
	svc	#0x80

	ldr	x9, [sp, #0xf8]
	msr	nzcv, x9
	ldp	x0, x1, [sp, #0x00]
	ldp	x2, x3, [sp, #0x10]
	ldp	x4, x5, [sp, #0x20]
	ldp	x6, x7, [sp, #0x30]
	ldp	x8, x9, [sp, #0x40]
	ldp	x10, x11, [sp, #0x50]
	ldp	x12, x13, [sp, #0x60]
	ldp	x14, x15, [sp, #0x70]
	ldp	x16, x17, [sp, #0x80]
	ldp	x18, x19, [sp, #0x90]
	ldp	x20, x21, [sp, #0xa0]
	ldp	x22, x23, [sp, #0xb0]
	ldp	x24, x25, [sp, #0xc0]
	ldp	x26, x27, [sp, #0xd0]
	ldp	x28, x29, [sp, #0xe0]
	ldr	x30, [sp, #0xf0]
	add	sp, sp, #0x120

	ldr	x8, [x16, #0x10]	// the instruction we replaced
	nop				// patched into a branch to the continuation

consolepath:
	.asciz "/dev/console"
mark:
	.ascii "\n<POOL>\n"
markend:
	.ascii "<END>\n"
