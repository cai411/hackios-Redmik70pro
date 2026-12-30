from pathlib import Path
import sys
p=Path(sys.argv[1]).parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(Path.home()/'manet-build/var53c20-clean'/p).read_bytes()
s=p.read_text()
k='\t\t\tdrawLayer(s, src, dst);\n\t\t\tOSDecrementAtomic'
assert s.count(k)==1
p.write_text('extern "C" void manet_c21_capture(unsigned,unsigned,const unsigned char *,unsigned);\n'+s.replace(k,'''			drawLayer(s, src, dst);
			if (fManetReadback && layer == 0 && sid && sid == s->sid && s->kpixels &&
			    s->info.pixelFormat == 0x42475241 && s->info.width == 828 && s->info.height == 1792 &&
			    s->info.bytesPerRow >= 3312 && !(s->info.bytesPerRow & 3) &&
			    s->holds((uint64_t)911 * s->info.bytesPerRow, 3312)) {
				manet_c21_capture(fSwapsShown + 1, sid, s->pixels() + (uint64_t)880 * s->info.bytesPerRow, s->info.bytesPerRow);
			}
			OSDecrementAtomic'''))
