#!/usr/bin/env bash
# Check build status from scheduler state.
# Usage: build_check.sh <output_dir>
set -euo pipefail
DIR="${1:?Usage: build_check.sh <output_dir>}"
cat "$DIR/.scheduler-state.json" | python3 -c "
import json, sys
s = json.load(sys.stdin)
files = s['files']
by_status = {}
for f in files.values():
    st = f['status']
    by_status[st] = by_status.get(st, 0) + 1
print(by_status)
for fid, f in sorted(files.items()):
    if f['status'] == 'failed':
        print(f'  FAILED: {fid} — {f.get(\"error\",\"?\")}')
"
