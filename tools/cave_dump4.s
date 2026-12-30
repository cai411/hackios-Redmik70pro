	.text
	.globl	_cave
	.p2align 2
_cave:
	sub	sp, sp, #0x90
	stp	x0, x1, [sp, #0x00]
	stp	x2, x3, [sp, #0x10]
	stp	x4, x5, [sp, #0x20]
	stp	x6, x7, [sp, #0x30]
	stp	x8, x9, [sp, #0x40]
	stp	x10, x11, [sp, #0x50]
	stp	x12, x13, [sp, #0x60]
	str	x30, [sp, #0x70]
	adr	x0, lpath
	mov	x1, #1
	mov	x2, #0
	mov	x16, #5
	svc	#0x80
	tbnz	w0, #31, 1f
	stur	w0, [sp, #0x78]
	b	2f
1:	mov	w0, #2
	stur	w0, [sp, #0x78]
2:
	adr	x1, mreg
	mov	x2, #7
	bl	emit
	mov	x1, sp
	mov	x2, #0x78
	bl	emit
	adr	x1, mstk
	mov	x2, #7
	bl	emit
	sub	x1, sp, #0x3a0		/* 0x400 before the caller's sp, minus our frame */
	mov	x2, #0x1800
	bl	emit
	adr	x1, mend
	mov	x2, #7
	bl	emit
	ldur	w0, [sp, #0x78]
	mov	x16, #6
	svc	#0x80
	ldp	x0, x1, [sp, #0x00]
	ldp	x2, x3, [sp, #0x10]
	ldp	x4, x5, [sp, #0x20]
	ldp	x6, x7, [sp, #0x30]
	ldp	x8, x9, [sp, #0x40]
	ldp	x10, x11, [sp, #0x50]
	ldp	x12, x13, [sp, #0x60]
	ldr	x19, [sp, #0x70]
	nop				/* patched into: bl _os_log_fault_impl */
	br	x19
emit:
	ldur	w0, [sp, #0x78]
	mov	x16, #4
	svc	#0x80
	ret
	.p2align 2
lpath:
	.asciz	"/dev/console"
	.p2align 2
mreg:	.ascii	"\n<REG>\n"
mstk:	.ascii	"\n<STK>\n"
mend:	.ascii	"\n<END>\n"
	.p2align 2
