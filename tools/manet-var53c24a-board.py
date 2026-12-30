from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c24-clean'/p).read_bytes()
s=p.read_text()
i=s.index('\t\treturn kIOReturnSuccess;',s.index('case kFBMethodNotifications:'))
assert s[:i].endswith('IOLockUnlock(fLock);\n')
s=s[:i]+'''		if (in[2] == 9 && in[0] != 0) {
			char name[32] = "?";
			proc_selfname(name, sizeof(name));
			if (!strcmp(name, "backboardd")) manet_c24a_prepare();
		}
'''+s[i:]
p.write_text('extern "C" void manet_c24a_prepare(void);\n'+s)
