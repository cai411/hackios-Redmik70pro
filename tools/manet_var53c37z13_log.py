"""Require Metal completion, direct Rust submission, hardware retirement and cleanup."""
import json
from pathlib import Path
import sys
from manet_var53c37z9_log import check as baseline
from manet_var53c37z11_log import copy_evidence
from manet_var53c37z12_log import submission


def check(text):
    report = baseline(text, 262144)
    copy = copy_evidence(text, metal=True)
    commit = submission(text, dedicated=True, metal=True)
    report.update(copy_z11=copy, commit_z13=commit,
                  verified_z13=report['verified_z9'] and copy['verified'] and commit['verified'])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')), indent=2))
