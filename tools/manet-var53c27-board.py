from pathlib import Path
import sys
d=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c26b-clean'
p=d.parent.parent/'arch/arm64/kernel/loader_return.c'
assert p.read_bytes()==(base/p).read_bytes()
s=p.read_text().replace('static char     loader_keep_line[512];','unsigned manet_link27;\nstatic char     loader_keep_line[512];')
k='loader_keep_line[loader_keep_line_len] = 0;'
assert s.count(k)==1
s=s.replace(k,k+r'''
	/* Timing hint only. No I/O, wakeup, or logging under the log lock. */
	if (!strncmp(loader_keep_line,"hakios26: manet-connect: pid=",sizeof("hakios26: manet-connect: pid=")-1)) {
		const char *at=loader_keep_line+sizeof("hakios26: manet-connect: pid=")-1;
		if (*at>='1' && *at<='9') {
			while (*at>='0' && *at<='9') at++;
			const char key[]=" step=display-link first=1 second=1 pending=0 at=";
			if (!strncmp(at,key,sizeof(key)-1))
				__atomic_store_n(&manet_link27,1u,__ATOMIC_RELEASE);
		}
	}''')
p.write_text(s)
p=d.parent/'iokit/MiniIOMobileFramebuffer.cpp'
assert p.read_bytes()==(base/p).read_bytes()
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('extern "C" void manet_c21_capture','extern "C" const unsigned *manet_strip27(unsigned,unsigned,unsigned);\nextern "C" void manet_c21_capture')
sub('\t\t\tdrawLayer(s, src, dst);\n\t\t\tif (fManetReadback','\t\t\tif (fManetReadback')
sub('sid, s->pixels(), s->info.bytesPerRow);\n\t\t\t}', 'sid, s->pixels(), s->info.bytesPerRow);\n\t\t\t}\n\t\t\tdrawLayer(s, src, dst);')
sub('struct RowJob {','struct RowJob {\n\tunsigned frame27, sid27;\n\tmutable unsigned used27;')
sub('job.pixels = s->pixels();','''job.pixels = s->pixels();
	job.frame27 = (!fOver && fManetReadback && sx==0 && sy==0 && sw==828 && sh==1792 &&
	    s->info.pixelFormat==0x42475241 && s->info.width==828 && s->info.height==1792) ? fSwapsShown+1 : 0;
	job.sid27=s->sid;
	job.used27=0;''')
sub('bool timely = scanWaitRows(y0 > 0', '''auto source27 = [&](unsigned line) -> const uint32_t * {
		const uint32_t *cpu=(const uint32_t *)(pixels+(size_t)line*stride);
		if (job->frame27 && line>=1680 && line<1688) {
			const uint32_t *gpu=manet_strip27(job->frame27,job->sid27,line-1680);
			if (gpu && !memcmp(cpu,gpu,3312)) {
				__atomic_fetch_or(&job->used27,1u<<(line-1680),__ATOMIC_RELAXED);
				return gpu;
			}
		}
		return cpu;
	};
	bool timely = scanWaitRows(y0 > 0''')
a=s.index('IOMobileFramebuffer::drawRows(')
b=s.index('#define SCAN_STRIPE',a)
t=s[a:b].replace('(const uint32_t *) (pixels + (size_t) (sy + row) * stride)','source27(sy+row)').replace('(const uint32_t *) (pixels + (size_t) (sy + row + 1) * stride)','source27(sy+row+1)').replace('(const uint32_t *) (pixels + (size_t) (sy + (int64_t) (y - py0) * sh / (py1 - py0)) * stride)','source27(sy + (int64_t) (y - py0) * sh / (py1 - py0))').replace('(const uint32_t *) (pixels + (size_t) (sy + y - py0) * stride)','source27(sy+y-py0)').replace('pixels + (size_t) (sy + y - py0) * stride + (size_t) sx * 4','source27(sy+y-py0)+sx')
assert t.count('source27(')==5
s=s[:a]+t+s[b:]
log=r'''if (job.used27) IOLog("manet-c27: draw=%u sid=%u rows=%#x\n",job.frame27,job.sid27,job.used27);'''
sub('drawRows(&job, cy0, cy1, fBlendRow);','drawRows(&job, cy0, cy1, fBlendRow);\n\t\t'+log)
sub('IOLockUnlock(fHelperLock);\n}\n\n/*\n * How evenly','IOLockUnlock(fHelperLock);\n\t'+log+'\n}\n\n/*\n * How evenly')
p.write_text(s)