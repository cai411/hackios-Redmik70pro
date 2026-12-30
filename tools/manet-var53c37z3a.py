"""z3a: isolate single clamped endpoints before halving a long source span."""
from pathlib import Path
import sys

HEADER = 'manet-var53c37z3-shadow.h'
OLD = '            while(!z3_fit(r->uv,first,n,rect))n/=2;'
NEW = '''            if(!z3_fit(r->uv,first,n,rect)){
                /* A single clamped sample is not a repeated edge. Removing
                 * it may expose a full affine interval. Preserve each original
                 * UV; every fit still has to pass z3's all-centers error test. */
                unsigned right=first+n-1;
                int left_edge=first==0 && !(r->uv[first]&255u);
                int right_edge=right==Z2_N-1 && !(r->uv[right]&255u);
                if(n>2 && right_edge && z3_fit(r->uv,first,n-1,rect)){
                    n--;
                }else if(n>2 && left_edge &&
                         (z3_fit(r->uv,first+1,n-1,rect) ||
                          (n>3 && right_edge && z3_fit(r->uv,first+1,n-2,rect)))){
                    n=1;
                    if(!z3_fit(r->uv,first,n,rect))return false;
                }else{
                    do { n/=2; } while(!z3_fit(r->uv,first,n,rect));
                }
            }'''

def generate(out):
    s=Path(__file__).with_name(HEADER).read_text()
    if s.count(OLD)!=1:
        raise ValueError('unexpected z3 planner')
    with (out/HEADER).open('x',newline='\n') as f:
        f.write(s.replace(OLD,NEW))

if __name__=='__main__':
    generate(Path(sys.argv[1]))
