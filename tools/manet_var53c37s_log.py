"""Wake hints describe the longest sampled sleep, not all time between swaps."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37r_log import check as previous, fields


def check(s):
    # Console records can interleave after the final field. Bound each
    # record before parsing and retain wake attribution if precision is lost.
    s = re.sub(r"(?<!\]: )manet-c30:", "\nmanet-c30:", s)
    report = previous(s)
    frames = {}
    for line in re.findall(r'desk37 p=[2-7] n=\d+ [^\r\n]*? done=\d+', s):
        row = fields(line)
        frames[row['id']] = row
    samples = {}
    for line in re.findall(r'(?:submitR|endR) id=\d+ [^\r\n]*? result=[0-9](?!\d)(?: precise=[01])?', s):
        sample = fields(line)
        frame = frames.get(sample['id'])
        if not frame:
            continue
        begin = line.startswith('submitR')
        if begin and sample['at'] != frame['begin']:
            continue
        if sample['same'] and sample.get('precise') and sample['usr'] <= sample['cpu']:
            sample['system'] = sample['cpu'] - sample['usr']
        record = samples.setdefault(sample['id'], dict(frame=frame))
        key = 'begin' if begin else 'end'
        if record.setdefault(key, sample) != sample:
            raise ValueError('conflicting wake samples')
    report['wake_samples'] = list(samples.values())
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
