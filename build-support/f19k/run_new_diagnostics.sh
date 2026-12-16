#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
host="$PWD/f19k/host/portable"
maps="$PWD/f19j/maps"
resources="$PWD/f19j/resources"
test -x "$host/f19h_exit_trace"
test -f "$maps/Japan_Hokkaido Region_Sapporo.mwm"
test -f "$resources/classificator.txt"
run() {
  local tag="$1"; shift
  local dst="$PWD/f19k/$tag"
  if [[ -e "$dst/exit_code" || -e "$dst/route_summary.tsv" ]]; then
    echo "$tag already ran; not repeating existing diagnostics" >&2
    return 0
  fi
  mkdir -p "$dst"
  local status=0
  { time timeout -k 5 90 "$host/lib/ld-linux-x86-64.so.2" --library-path "$host/lib" "$host/f19h_exit_trace" "$maps" "$resources" "$dst" "$@" >"$dst/stdout.log" 2>"$dst/stderr.log"; } 2>"$dst/timing.txt" || status=$?
  printf '%s\n' "$status" >"$dst/exit_code"
  echo "$tag exit=$status"
  if [[ "$status" == 0 && -f "$dst/route_summary.tsv" ]]; then
    cat "$dst/route_summary.tsv"
    python f19k/analyze_final.py "$dst"
  else
    tail -15 "$dst/stderr.log"
  fi
}
# Same F19J selected route to measure previously unrecorded components; not a repeated PASS verification.
run urban_components 2 43.0597 141.3507 43.0637 141.3520
# F19H corridor patches now present: new candidate evaluation, no forced waypoint.
run west_candidate1 1 43.9220 141.7250 43.9425 141.6500
# Only if a separate recommended-route comparison remains necessary, run this explicitly.
# run west_recommended 0 43.9220 141.7250 43.9425 141.6500
