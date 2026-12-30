"""Compare same auto gestures and timing windows. No inference of panel FPS."""
import csv,re,sys
from pathlib import Path
from manet_var53c37l_log import check
def rows():
    for p in sorted(Path('dist').glob('xnu-var53c37l*-auto-container-t306*.log')):
        s=p.read_text(errors='replace')
        r=check(s)
        cpu=sorted(set(map(int,re.findall(r'psci CPU_ON cpu (\d+)',s))))
        for phase in ['horizontal','swipe','later','all','settle','coast','release1']:
            t=r['ca'][phase]
            def q(k,which='median'):
                return round(t[k][which],3) if t[k] else None
            yield [p.name,phase,'/'.join(map(str,cpu)),r['reg_complete'],r['hid_verified'],r['gpu'].get('verified'),
                t['n'],t['matched'],t['late'],round(100*t['late']/t['n'],2) if t['n'] else None,
                q('interval'),q('interval','p95'),q('interval','max'),q('swap'),q('swap','p95'),t['swap_majority'],
                q('long_pre'),q('long_swap'),q('long_post'),t['sb']['n'],t['bb']['n'],
                r['input'].get('raw_mean_ms'),r['input'].get('raw_peak_ms'),r['desktop']['missing']]
if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('log phase secondary_cpu_on registered strict_hid gpu frames matched long50 long_pct interval_ms p95_ms max_ms swap_ms swap_p95_ms swap_majority long_pre_ms long_swap_ms long_post_ms sb_samples bb_samples read_mean_ms read_peak_ms missing'.split())
    w.writerows(rows())
