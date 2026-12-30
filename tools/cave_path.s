	.text
	.globl	_cave
	.p2align 2
_cave:
	sub	sp, sp, #0xe0
	stp	x0, x1, [sp, #0x00]
	stp	x2, x3, [sp, #0x10]
	stp	x4, x5, [sp, #0x20]
	stp	x6, x7, [sp, #0x30]
	stp	x8, x9, [sp, #0x40]
	stp	x10, x11, [sp, #0x50]
	stp	x12, x13, [sp, #0x60]
	adr	x0, lpath
	mov	x1, #1
	mov	x2, #0
	mov	x16, #5
	svc	#0x80
	tbnz	w0, #31, 1f
	stur	w0, [sp, #0xd0]
	b	2f
1:	mov	w0, #2
	stur	w0, [sp, #0xd0]
2:
	adr	x1, mtag
	mov	x2, #7
	bl	emit
	mov	x1, sp
	mov	x2, #0xd0
	bl	emit
	ldr	x9, [sp, #0x10]
	cbz	x9, 3f
	mov	x1, x9
	mov	x2, #0x40
	bl	emit
	ldr	x8, [x9, #0x10]
	cbz	x8, 3f
	movz	x10, #0x1000, lsl #32
	cmp	x8, x10
	b.hs	3f
	mov	x1, x8
	mov	x2, #0x60
	bl	emit
3:
	adr	x1, mend
	mov	x2, #7
	bl	emit
	ldur	w0, [sp, #0xd0]
	mov	x16, #6
	svc	#0x80
	ldp	x0, x1, [sp, #0x00]
	ldp	x2, x3, [sp, #0x10]
	ldp	x4, x5, [sp, #0x20]
	ldp	x6, x7, [sp, #0x30]
	ldp	x8, x9, [sp, #0x40]
	ldp	x10, x11, [sp, #0x50]
	ldp	x12, x13, [sp, #0x60]
	add	sp, sp, #0xe0
	nop				/* patched into: b 0x1bc156244 */

	.p2align 2
emit:
	ldur	w0, [sp, #0xd0]
	mov	x16, #4
	svc	#0x80
	ret

	.p2align 2
lpath:	.asciz	"/dev/console"
	.p2align 2
mtag:	.ascii	"\n<PATH>\n"
mend:	.ascii	"\n<END>\n"
	.p2align 2
