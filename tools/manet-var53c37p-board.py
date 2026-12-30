"""Snapshot drawer count once per swap. Keep the helper pool allocated."""
from pathlib import Path
import sys

fb = Path(sys.argv[1]).parent / 'iokit/MiniIOMobileFramebuffer.cpp'
base = Path.home() / 'manet-build/var53c37o-clean'
assert fb.read_bytes() == (base / fb).read_bytes()
source = fb.read_text()


def change(old, new, count=1):
    global source
    assert source.count(old) == count, old
    source = source.replace(old, new)


change('unsigned        fThreads;', """unsigned        fThreads;
    unsigned fFrameDrawers, fUsedDrawers;
    unsigned fActiveHelpers;  /* guarded by fHelperLock */""")
change('updateDrawerO(0,pinnedO);', """updateDrawerO(0,pinnedO);
        fFrameDrawers = pinnedO && fThreads > 2 ? 2 : fThreads;
        fUsedDrawers = 0;""")
# Excluded helpers may miss whole generations. Check eligibility under the
# lock before reading the stack-backed job, including after spurious wakeups.
change('while (fb->fHelperGeneration == done) {',
       'while (fb->fHelperGeneration == done || index >= fb->fActiveHelpers) {')
for name in ('copyJob', 'job'):
    change(f'fHelperJob = &{name};\n\tfHelpersBusy = fThreads - 1;',
           f'fHelperJob = &{name};\n    fActiveHelpers = {name}.workers34 - 1;\n    fHelpersBusy = fActiveHelpers;')
change('copyJob.target = fScanTarget;', """copyJob.target = fScanTarget;
    copyJob.workers34 = fFrameDrawers;""")
change('/ fb->fThreads)', '/ job->workers34)', 2)
change('fPanelHeight / fThreads)', 'fPanelHeight / copyJob.workers34)')
change('/ fThreads)', '/ job->workers34)', 2)
change('(int32_t) fThreads * SCAN_STRIPE', '(int32_t) job->workers34 * SCAN_STRIPE')
change('fHelpersStarted+1<fThreads)?1:fThreads;', 'fHelpersStarted+1<fThreads)?1:fFrameDrawers;')
change('if(job.workers34==1){', """if (job.workers34 > fUsedDrawers) fUsedDrawers = job.workers34;
    if(job.workers34==1){""")
change(r'id=%u begin=%llu end=%llu done=%llu\n",',
       r'id=%u cap=%u workers=%u begin=%llu end=%llu done=%llu\n",')
change('swapWord(swap,SWAP_ID),\n                (unsigned long long)micros(beginL)',
       'swapWord(swap,SWAP_ID), fFrameDrawers, fUsedDrawers,\n                (unsigned long long)micros(beginL)')
fb.write_text(source)
