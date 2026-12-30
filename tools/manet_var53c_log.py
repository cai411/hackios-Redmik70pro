"""Keep GPU execution evidence independent from the power-off outcome."""
import re
import sys
from pathlib import Path
from manet_var53b5x_log import access, core_ack, start, power

def steps(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: c53 ([^\r\n]+)',text)))
    def reply(echo,tx,rx):
        return fr'reply=0x[0-9a-f]*10[34]83 echo=0x{echo} status=0 cmd={tx}/{tx} msg={rx}/{rx+4}'
    tests=[
        r'cb0 begin sid=0 pages=42 irq=709',
        r'published=1 ctl=0x27 fsr=(0|0x400) global=0 irq=0',
        r'registers begin',r'cgc=1',r'bases=1',r'send=0xd00b83',
        reply('d00b83',296,80),r'init=1 fsr=(0|0x400)',
        r'send=0xe00883',reply('e00883',304,84),
        r'proof reply=1 bad=0 first=0x534d3836 last=0x13579bdf executed=1',
        r'final fsr=(0|0x400) global=0 irq=0 info=0x[0-9a-f]+']
    passed=0
    for row,pattern in zip(rows,tests):
        if not re.fullmatch(pattern,row):break
        passed+=1
    return passed>=2,passed>=5,passed>=8,passed==len(tests)==len(rows)

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    mapped,base,init,proof=steps(text)
    read,sent=access(text)
    on,off=power(text)
    executed=all((core_ack(text),start(text),read,proof))
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c53 |b5[xywv] |b5u start|b5f (?:end|state))[^\r\n]+',text)):print(row)
    print(f'published={mapped} bases={base} init={init} memory_proof={executed} release_sent={sent} off={off}')
    sys.exit(0 if executed and sent and on and off else 1)
