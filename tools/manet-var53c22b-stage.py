from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c22-pair.h'
s=p.read_text()
k='        if(c53_result[1]==5){two=c22_now();break;}'
assert s.count(k)==1
s=s.replace(k,'''        if(!two && c53_result[1]==5)two=c22_now();
        /* Independent DMA words are not a coherent snapshot. A transition
         * between reads must not terminate polling of the other word. */
        if(one && two)break;''')
s=s.replace('    uint64_t check=c22_now();','''    hakios_say("manet-gpu: c22b last_seen=%llu first_late=%u\\n",
        (unsigned long long)(two-kick),(unsigned)(one>two));
    uint64_t check=c22_now();''')
s=s.replace('(unsigned long long)(two-kick),(unsigned long long)(end-check)', '(unsigned long long)((two>one?two:one)-kick),(unsigned long long)(end-check)')
p.write_text(s)
