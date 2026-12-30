"""One observation per boot. Duplicate console replays are not independent samples."""
import csv,re,sys
from pathlib import Path
def unique(s,pat):
    v=set(re.findall(pat,s))
    return int(v.pop()) if len(v)==1 else None
def history():
    for p in sorted(Path('dist').glob('xnu-var53c37*auto-container-t306*.log')):
        s=p.read_text(errors='replace')
        yield [p.name,unique(s,r'gate37 ready=1 waits=(\d+)'),unique(s,r'hid36 reader=(\d+)'),
               unique(s,r'hid36 reader=\d qos=-?\d+ client_null=\d+ create_null=(\d+)')]
if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['file','main_queue_poll_count','virtual_reader','create_null'])
    w.writerows(history())
