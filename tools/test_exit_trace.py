"""Check the opt-in SYS_exit observer against the pinned upstream source."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "hk/kernel/patches/0006-bsd-process.patch"
PATH = "bsd/dev/arm/systemcalls.c"
ORIGINAL = ROOT / "dist/manet-xnu-check" / PATH

STUBS = r"""
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define MAXCOMLEN 16
#define SYS_exit 1
#define EJUSTRETURN (-2)
#define ERESTART (-1)
#define __improbable(x) (x)
#define PE_parse_boot_arg_str(...) 0
#define hakios_tl printf
#define proc_getpid(p) 42
#define find_user_regs(t) ((struct arm_saved_state *)1)
#define is_saved_state64(s) 1
#define get_saved_state_fp(s) 0
#define get_saved_state_lr(s) 0x1234ULL
#define hakios_task_slide() 0U
#define copyin(a,b,c) 1
typedef uint64_t syscall_arg_t;
struct proc { char p_comm[MAXCOMLEN + 1]; };
"""

CASES = r"""
int main(void) {
    struct proc p = {"SpringBoard"};
    syscall_arg_t args[4] = {1};
    hakios_errtrace(&p, SYS_exit, args, 0);
    const char *specs[] = {"*:0:1", "other:0:1", "SpringBoard:0",
                          "SpringBoard:28:1", "SpringBoard:0:2", "SpringBoard:0:1"};
    for (int i=0; i<6; ++i) {
        hakios_errtrace_set(specs[i]);
        hakios_errtrace(&p, SYS_exit, args, 0);
    }
    hakios_errtrace_set("SpringBoard:28");
    hakios_errtrace(&p, 4, args, 28);
    return 0;
}
"""


class ExitTraceTest(unittest.TestCase):
    def test_trace(self):
        self.assertEqual(hashlib.sha256(ORIGINAL.read_bytes()).hexdigest(),
                         "7eb44232e6da37c8e6f5d2317ed5cf1d55d02032410b0ddf7007e4ca7b495df4")
        with tempfile.TemporaryDirectory(dir=ROOT / "dist") as tmp:
            target = Path(tmp) / PATH
            target.parent.mkdir(parents=True)
            shutil.copyfile(ORIGINAL, target)
            subprocess.run(["git", "apply", "--include=" + PATH, str(PATCH)], cwd=tmp, check=True)
            src = target.read_text(encoding="utf-8")
            self.assertLess(src.index("if (__improbable(syscode == SYS_exit))"),
                            src.index("error = (*(callp->sy_call))"))
            config = src[src.index("static char hakios_errtrace_name"):src.index("static int\nhakios_errtrace_sysctl")]
            start = src.index("static void\nhakios_errtrace(")
            observer = src[start:src.index("void\nunix_syscall(", start)]
            exe = Path(tmp) / "trace.exe"
            subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-O2", "-x", "c", "-", "-o", exe],
                           input=(STUBS + config + observer + CASES).encode(), check=True)
            lines = subprocess.check_output([exe], text=True).splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], "errtrace: SpringBoard[42] exit status=1 on entry")
        self.assertEqual(lines[1], "errtrace:   slide 0 lr 1234:")
        self.assertIn("syscall 4 -> 28", lines[2])


if __name__ == "__main__":
    unittest.main()
