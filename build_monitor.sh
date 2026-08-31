#!/usr/bin/env bash
# Sleep then check build status. Use as a background wakeup.
# Usage: build_monitor.sh <output_dir> <sleep_seconds>
# Ensures only one instance per delay value runs at a time.
set -euo pipefail
DIR="${1:?Usage: build_monitor.sh <output_dir> <sleep_seconds>}"
DELAY="${2:?Specify sleep seconds}"

PIDFILE="/tmp/build_monitor_${DELAY}.pid"

# Refuse to start if another monitor with the same delay is already running
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    exit 0
fi
echo $$ > "$PIDFILE"
trap "rm -f $PIDFILE" EXIT

sleep "$DELAY"
echo "=== CHECK @ $(date) (${DELAY}s monitor) ==="
"$(dirname "$0")/build_check.sh" "$DIR"

# Check if the other monitor type is running
if [ "$DELAY" = "127" ]; then
    other_delay="1024"
else
    other_delay="127"
fi
other_pidfile="/tmp/build_monitor_${other_delay}.pid"
if ! ([ -f "$other_pidfile" ] && kill -0 "$(cat "$other_pidfile")" 2>/dev/null); then
    echo "WARNING: No ${other_delay}s monitor running. Start one with:"
    echo "  $(dirname "$0")/build_monitor.sh $DIR $other_delay"
fi

