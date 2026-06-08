#!/usr/bin/env bash
# Periodically write build status to pisces/current-status.txt.
# When the build completes (no building/pending), write pisces/build-is-complete.txt and exit.
# Usage: build_status_writer.sh <output_dir> [interval_seconds]
set -euo pipefail
DIR="${1:?Usage: build_status_writer.sh <output_dir> [interval]}"
INTERVAL="${2:-60}"
PISCES="$(dirname "$0")/../pisces"

while true; do
    status=$(cat "$DIR/.scheduler-state.json" | python3 -c "
import json, sys, time
s = json.load(sys.stdin)
files = s['files']
by_status = {}
for f in files.values():
    st = f['status']
    by_status[st] = by_status.get(st, 0) + 1

total = len(files)
complete = by_status.get('complete', 0)
building = by_status.get('building', 0)
pending = by_status.get('pending', 0)
failed = by_status.get('failed', 0)
blocked = by_status.get('blocked', 0)

print(f'PiscesDB Phase 2 Build Status — {time.strftime(\"%Y-%m-%d %H:%M:%S\")}')
print(f'Complete: {complete}/{total} ({100*complete//total}%)')
print(f'Building: {building}')
print(f'Pending:  {pending}')
print(f'Failed:   {failed}')
print(f'Blocked:  {blocked}')
print()
for fid, f in sorted(files.items()):
    st = f['status']
    line = f'  {st:10s} {fid}'
    if st == 'failed':
        line += f' — {f.get(\"error\",\"?\")}'
    print(line)

if building == 0 and pending == 0:
    print()
    print('BUILD FINISHED')
    sys.exit(42)
" 2>&1) || exit_code=$?

    echo "$status" > "$PISCES/current-status.txt"

    if [ "${exit_code:-0}" = "42" ]; then
        echo "$status" > "$PISCES/build-is-complete.txt"
        echo "Build finished. Wrote build-is-complete.txt"
        exit 0
    fi

    sleep "$INTERVAL"
done
