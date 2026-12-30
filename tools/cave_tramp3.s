// Skips libobjc's trampoline table machinery entirely: every request for a
// block trampoline gets the same stub, which loads the block's own invoke
// pointer and jumps to it.
//
// Entry is the original function prologue (pacibsp) so nothing has been
// pushed yet; a plain ret returns to the caller with x0 = trampoline.

	.text
	.globl	_cave

_cave:
	adr	x0, impl
	ret

impl:
	ldr	x8, [x0, #0x10]		// invoke, straight out of the block
	br	x8
	nop				// patched into a branch to the continuation
