"""Summarize five RAM tests. Do not assign extra server replies to the reader."""
from pathlib import Path
import csv,sys
from manet_var53c37j_log import check
def compare():
    for v,tail in [('j',''),('j','a'),('j1',''),('j1','a'),('j1','b')]:
        p=Path('dist')/f'xnu-var53c37{v}-auto-container-t306{tail}.log'
        r=check(p.read_text(errors='replace'))
        reg=r['registration']
        matched=r['rpc_pairs'][:len(reg)] if r['touch_alignment'] else []
        end=r['acks'][-1] if r['acks'] else {}
        yield [p.name, r['timing'][0][0]/1000 if r['timing'] else None,
               len(reg),r['touch_alignment'],sum(x['state']=='missing_id' for x in matched),
               sum(x['state']=='nonzero_id' for x in matched),len(r['rpc_unpaired']),
               r['reg_complete'],r['queue_verified'],r['hid_verified'],
               *(end.get(k) for k in ['raw','merge','drop','pass','down','move','up','fail']),
               r['input'].get('raw_mean_ms'),r['input'].get('raw_peak_ms'),
               r['gpu'].get('verified'),r['gpu'].get('display_interval_ms',{}).get('p95')]
if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('log main_ms attempts aligned zero_id nonzero_id unpaired opened pure_queue strict_hid raw merged dropped routed down move up failures read_mean_ms read_peak_ms gpu display_p95_ms'.split())
    w.writerows(compare())
