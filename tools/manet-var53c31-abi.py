from pathlib import Path
import sys,re
d=Path(sys.argv[1])
s=' '.join((d/'thread.h').read_text().split())
assert re.search(r'extern kern_return_t kernel_thread_start_priority\( thread_continue_t continuation, void \*parameter, integer_t priority, thread_t \*new_thread\);',s)
assert re.search(r'#define BASEPRI_KERNEL\s+\(MINPRI_KERNEL \+ 1\)\s+/\* 81 \*/',(d/'sched.h').read_text())
