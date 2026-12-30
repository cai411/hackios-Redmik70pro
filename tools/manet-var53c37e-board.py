"""Only the registered touch reader may submit bounded diagnostic counters."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'input.c'
assert p.read_bytes()==(Path.home()/'manet-build/var53c37auto-clean/hk/drivers/board/input.c').read_bytes()
s=p.read_text()
assert s.count('.d_ioctl = eno_ioctl')==1
s=s.replace('.d_ioctl = eno_ioctl','.d_ioctl = touch_report37')
i=s.index('static const struct cdevsw touch_cdevsw')
p.write_text(s[:i]+r"""
#include <sys/ioccom.h>
typedef unsigned touch_stats37[12];
static int
touch_report37(__unused dev_t dev, u_long cmd, caddr_t data, __unused int flag, __unused struct proc *p)
{
    static unsigned reports;
    if (!manet_input_trace || cmd != _IOW('H', 37, touch_stats37)) return ENOTTY;
    int pid = proc_selfpid();
    lck_mtx_lock(&touch_lock);
    bool allow = pid > 0 && pid == touch_reader && reports < 16;
    if (allow) reports++;
    lck_mtx_unlock(&touch_lock);
    if (!allow) return EPERM;
    unsigned *a = (unsigned *)data;
    printf("manet-c30: ack37 pid=%d raw=%u merge=%u drop=%u wake=%u pass=%u down=%u move=%u up=%u fail=%u live=%u late=%u peak_us=%u\n",
        pid,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8],a[9],a[10],a[11]);
    return 0;
}

"""+s[i:])
