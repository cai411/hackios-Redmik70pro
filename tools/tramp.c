/* Minimal stand-in for Apple's /usr/lib/libobjc-trampolines.dylib.
 *
 * libobjc dlopens this library on iOS builds that cannot synthesize block
 * trampolines in the shared cache, then dlsyms _objc_blockTrampolineImpl and
 * _objc_blockTrampolineStart.  Both are only ever *called* through the
 * resolved pointer, and only for blocks that escape to the heap with a
 * trampoline-required ABI, so returning NULL is enough to keep every daemon
 * alive here.
 */

void *_objc_blockTrampolineImpl(void)
{
    return 0;
}

void *_objc_blockTrampolineStart(void)
{
    return 0;
}
