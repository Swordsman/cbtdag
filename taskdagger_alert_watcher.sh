#!/usr/bin/env bash
# Blocks on the scheduler alert FIFO and prints events as they arrive.
# Usage: taskdagger_alert_watcher.sh <build-output-dir>
set -euo pipefail
PIPE="${1:?usage: $0 <build-output-dir>}/.alerts"
if [[ ! -p "$PIPE" ]]; then
  echo "Waiting for alert pipe at $PIPE ..." >&2
  while [[ ! -p "$PIPE" ]]; do sleep 0.5; done
fi
echo "Connected to $PIPE" >&2
while IFS= read -r line; do
  ts=$(echo "$line" | jq -r '.t // empty' 2>/dev/null)
  ev=$(echo "$line" | jq -r '.event // "?"' 2>/dev/null)
  fid=$(echo "$line" | jq -r '.file // ""' 2>/dev/null)
  detail=$(echo "$line" | jq -r '.detail // ""' 2>/dev/null)
  printf "[%s] %-8s %-30s %s\n" "$(date -d @"$ts" +%H:%M:%S 2>/dev/null || echo "$ts")" "$ev" "$fid" "$detail"
done < "$PIPE"
echo "Alert pipe closed." >&2
