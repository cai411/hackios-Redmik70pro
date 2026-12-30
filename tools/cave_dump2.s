	.text
	.globl	_cave
	.p2align 2
_cave:
	sub	sp, sp, #0x60
	stp	x0, x1, [sp, #0x00]
	stp	x2, x3, [sp, #0x10]
	stp	x4, x5, [sp, #0x20]
	adr	x0, lpath
	mov	x1, #1			/* O_WRONLY */
	mov	x2, #0
	mov	x16, #5			/* open */
	svc	#0x80
	tbnz	w0, #31, 1f
	stur	w0, [sp, #0x30]
	b	2f
1:	mov	w0, #2			/* fall back to fd 2 */
	stur	w0, [sp, #0x30]
2:
	ldur	w0, [sp, #0x30]
	mov	x1, sp
	mov	x2, #0x30
	mov	x16, #4			/* write */
	svc	#0x80
	ldur	w0, [sp, #0x30]
	add	x1, sp, #0x60
	mov	x2, #0x300
	mov	x16, #4
	svc	#0x80
	ldur	w0, [sp, #0x30]
	mov	x16, #6			/* close */
	svc	#0x80
	ldp	x0, x1, [sp, #0x00]
	ldp	x2, x3, [sp, #0x10]
	ldp	x4, x5, [sp, #0x20]
	add	sp, sp, #0x60
	mov	x17, x30
	nop				/* patched into: bl _os_log_fault_impl */
	br	x17
lpath:
	.asciz	"/dev/console"
	.p2align 2
