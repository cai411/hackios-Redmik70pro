	.text
	.globl	_cave
	.p2align 2
_cave:
	sub	sp, sp, #0x40
	stp	x0, x1, [sp, #0]
	stp	x2, x3, [sp, #16]
	stp	x4, x5, [sp, #32]
	/* write(2, sp, 0x30) */
	mov	x0, #2
	mov	x1, sp
	mov	x2, #0x30
	mov	x16, #4
	svc	#0x80
	/* write(2, saved_sp, 0x300) */
	mov	x0, #2
	add	x1, sp, #0x40
	mov	x2, #0x300
	mov	x16, #4
	svc	#0x80
	ldp	x0, x1, [sp, #0]
	ldp	x2, x3, [sp, #16]
	ldp	x4, x5, [sp, #32]
	add	sp, sp, #0x40
	movz	x16, #0x8e90
	movk	x16, #0x0108, lsl #16
	movk	x16, #0x1, lsl #32
	br	x16
