"""Require both marker readbacks and measure the full pair through RPTR retirement."""
from pathlib import Path
import sys
from manet_var53c22_log import check as pair

def check(text):
    return pair(text,retirement=True,hz=1000000000)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
