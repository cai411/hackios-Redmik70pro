from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c24a-clean'/p).read_bytes()
s=p.read_text()
a=s.index('\t\tif (in[2] == 9 && in[0] != 0) {')
b=s.index('\t\treturn kIOReturnSuccess;',a)
s=s[:a]+s[b:]
i=s.index('\t\treturn kIOReturnSuccess;',s.index('case kFBMethodGetDisplaySize:'))
assert s[:i].endswith('args->scalarOutputCount = 2;\n')
s=s[:i]+'''		{
			char name[32] = "?";
			proc_selfname(name, sizeof(name));
			if (!strcmp(name, "backboardd")) manet_c24a_prepare();
		}
'''+s[i:]
assert s.count('manet_c24a_prepare();')==1
p.write_text(s)
