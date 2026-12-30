"""Use same three-frame source hash sampling for j1 and k. Not a panel FPS measurement."""
from pathlib import Path
from manet_var53c37k_log import check
import csv,sys
def rows():
    for p in sorted(Path('dist').glob('xnu-var53c37*-auto-container-t306*.log')):
        if not p.name.startswith(('xnu-var53c37j1-','xnu-var53c37k')):continue
        r=check(p.read_text(errors='replace'))
        d=r['desktop']['later']
        h=r['desktop']['horizontal']
        timing=r['timing']
        m=r['desktop']['all']
        def med(record,key='median'):
            return round(record[key],3) if record else None
        yield [p.name,r['hid_verified'],r['gpu']['verified'],timing[0][0]/1000 if timing else None,
               med(d['changes'],'n'),med(d['changes']),med(d['changes'],'p95'),med(d['samples']),
               d['swaps']['n'] or None,med(d['redraw']['compare']),med(d['redraw']['base']),med(d['redraw']['base'],'p95'),
               med(d['swaps']['interval']),med(d['swaps']['interval'],'p95'),d['swaps']['long50'] if d['swaps']['n'] else None,
               d['swaps']['low_draw_long'] if d['swaps']['n'] else None,m['avoided_pct'],r['input'].get('raw_mean_ms'),r['input'].get('raw_peak_ms'),
               h['swaps']['n'],h['swaps']['long50'],med(h['swaps']['interval'],'p95'),
               h['stages']['n'],h['stages']['gap_majority'],med(h['stages']['gap']),med(h['stages']['queue'])]
if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('log strict_hid gpu main_ms changed_windows later_changed_median_ms later_changed_p95_ms later_sample_median_ms later_swaps later_redraw_compare_ms later_redraw_base_ms later_redraw_base_p95_ms later_interval_ms later_interval_p95_ms later_long50 later_long50_draw_under10 avoided_pct read_ms read_peak_ms horizontal_swaps horizontal_long50 horizontal_interval_p95_ms horizontal_staged horizontal_gap_majority horizontal_long_gap_ms horizontal_long_queue_ms'.split())
    w.writerows(rows())
