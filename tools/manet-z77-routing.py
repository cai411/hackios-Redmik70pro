from pathlib import Path
def attach(parts):
    parts['manet-z76-live.inc']=Path(__file__).with_name('manet-z77-live.inc').read_bytes()
    # No temporary snapshot matching in held gestures without a swap scope.
    k='manet-z26-client.inc'
    old=b'return g==2 && c50_current.task'
    assert parts[k].count(old)==1
    parts[k]=parts[k].replace(old,b'return (g==2 || (g==1 && ZB_GET(c76_held)>=2)) && c50_current.task')
    return parts
