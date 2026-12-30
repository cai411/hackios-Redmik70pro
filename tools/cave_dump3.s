	.text
	.globl	_cave
	.p2align 2
_cave:
	sub	sp, sp, #0x70
	stp	x0, x1, [sp, #0x00]
	stp	x2, x3, [sp, #0x10]
	stp	x4, x5, [sp, #0x20]
	str	x30, [sp, #0x30]
	adr	x0, lpath
	mov	x1, #1			/* O_WRONLY */
	mov	x2, #0
	mov	x16, #5			/* open */
	svc	#0x80
	tbnz	w0, #31, 1f
	stur	w0, [sp, #0x38]
	b	2f
1:	mov	w0, #2			/* fall back to fd 2 */
	stur	w0, [sp, #0x38]
2:
	adr	x1, mreg
	mov	x2, #7
	bl	emit
	mov	x1, sp
	mov	x2, #0x38
	bl	emit
	adr	x1, mstk
	mov	x2, #7
	bl	emit
	add	x1, sp, #0x70
	mov	x2, #0x300
	bl	emit
	adr	x1, mend
	mov	x2, #7
	bl	emit
	ldur	w0, [sp, #0x38]
	mov	x16, #6			/* close */
	svc	#0x80
	ldp	x0, x1, [sp, #0x00]
	ldp	x2, x3, [sp, #0x10]
	ldp	x4, x5, [sp, #0x20]
	ldr	x19, [sp, #0x30]	/* caller lr, callee-saved across the stub */
	nop				/* patched into: bl _os_log_fault_impl */
	br	x19
emit:
	ldur	w0, [sp, #0x38]
	mov	x16, #4			/* write */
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
