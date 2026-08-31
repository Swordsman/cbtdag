#!/usr/bin/env bash
# Periodically digest new build output from all workers via ds.
# Usage: build_digest.sh <output_dir> [interval_seconds] [digest_out]

set -euo pipefail

OUT_DIR="${1:?Usage: build_digest.sh <output_dir> [interval] [digest_out]}"
INTERVAL="${2:-60}"
DIGEST_OUT="${3:-${OUT_DIR}/digest.out}"

if ! command -v ds >/dev/null 2>&1; then
    echo >&2 "ERROR: 'ds' command not found. Install it or add it to PATH."
    exit 1
fi

declare -A OLD_COUNT

while true; do
    batch=""
    for f in "$OUT_DIR"/*.out "$OUT_DIR"/*.think; do
        [ -f "$f" ] || continue
        fname="$(basename "$f")"
        old="${OLD_COUNT[$fname]:-0}"
        new="$(wc -l < "$f")"
        delta=$((new - old))
        if [ "$delta" -gt 0 ]; then
            chunk="$(tail -n "$delta" "$f")"
            batch+="<<====<<${fname}>>====>"$'\n'"${chunk}"$'\n'
        fi
        OLD_COUNT[$fname]=$new
    done

    if [ -n "$batch" ]; then
        echo "$batch" | ds -m flash --persist off \
            --out "$DIGEST_OUT" \
            "Summarize this build output. For each worker, note: progress, any errors, whether it looks stuck. Be terse — bullet points only."
    fi

    sleep "$INTERVAL"
done
