#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
host="$PWD/f19l/host/portable"
maps="$PWD/f19j/maps"
resources="$PWD/f19j/resources"
test -x "$host/f19h_exit_trace"
test -f "$maps/Japan_Hokkaido Region_Sapporo.mwm"
run() {
 local name="$1"; shift
 local dst="$PWD/f19l/$name"
 if [[ -e "$dst/exit_code" || -e "$dst/route_summary.tsv" ]]; then
   echo "$name previously executed; no repetition" >&2
   return 0
 fi
 mkdir -p "$dst"
 printf '%s\n' "$*" > "$dst/arguments.txt"
 local status=0
 { time timeout -k 5 100 "$host/lib/ld-linux-x86-64.so.2" --library-path "$host/lib" "$host/f19h_exit_trace" "$maps" "$resources" "$dst" "$@" >"$dst/stdout.log" 2>"$dst/stderr.log"; } 2>"$dst/timing.txt" || status=$?
 printf '%s\n' "$status" > "$dst/exit_code"
 echo "$name exit=$status"
 if [[ "$status" == 0 && -f "$dst/route_summary.tsv" ]]; then
   cat "$dst/route_summary.tsv"
   python3 f19l/analyze_f19l.py "$dst"
 else
   tail -c 1200 "$dst/stderr.log"
 fi
}
# Previously FAILED duplicate-motorway acceptance on the old source; test the changed source exactly once.
run west_overlap_fixed 1 43.9220 141.7250 43.9425 141.6500
# New corridor-spanning comparison (explicitly selected endpoints, not an existing PASS test).
run through_corridor 1 43.7235 142.0523 43.9409 141.6369
# A genuine user-requested return via an explicit checkpoint; overlaps across legs are permitted.
run user_waypoint_return 1 43.9220 141.7250 43.9425 141.6500 43.9220 141.7250
