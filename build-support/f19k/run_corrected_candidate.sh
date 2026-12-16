#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
host="$PWD/f19k/order_host/portable"
maps="$PWD/f19j/maps"
resources="$PWD/f19j/resources"
dst="$PWD/f19k/west_candidate_order_fixed"
test -x "$host/f19h_exit_trace"
test -f "$maps/Japan_Hokkaido Region_Sapporo.mwm"
test -f "$resources/classificator.txt"
if [[ -e "$dst/exit_code" || -e "$dst/route_summary.tsv" ]]; then
  echo "Corrected diagnostic already recorded; not repeating." >&2
  exit 0
fi
mkdir -p "$dst"
status=0
{ time timeout -k 5 90 "$host/lib/ld-linux-x86-64.so.2" --library-path "$host/lib" "$host/f19h_exit_trace" "$maps" "$resources" "$dst" 1 43.9220 141.7250 43.9425 141.6500 >"$dst/stdout.log" 2>"$dst/stderr.log"; } 2>"$dst/timing.txt" || status=$?
printf '%s\n' "$status" >"$dst/exit_code"
echo "new version corrected candidate diagnostic exit=$status"
test "$status" = 0
cat "$dst/route_summary.tsv"
python f19k/analyze_final.py "$dst"
python - "$dst" <<'PY'
import csv, json,sys,collections,pathlib
d=pathlib.Path(sys.argv[1])
j=json.loads((d/'F19K_analysis.json').read_text())
r=j['routes'][0]['route']; c=j['candidates']
by=collections.defaultdict(set); dist=collections.defaultdict(float)
for row in csv.DictReader((d/'route_segments.tsv').open(),delimiter='\t'):
 if row['route']!='primary' or not int(row['road_options'])&4: continue
 k=(row['region'],row['feature'],row['segment'])
 by[k].add(row['forward']);dist[k,row['forward']]+=float(row['interval_metres'])
both=[k for k,v in by.items() if len(v)>1]
chosen=[x for x in c if x['chosen']=='1']
refs=[{k:x[k] for k in ('ordinal','feature','name','junction_ref')} for x in csv.DictReader((d/'route_names.tsv').open(),delimiter='\t') if x['route']=='primary' and x['is_link']=='1' and x['junction_ref']]
out={'route':r,'candidate_record_count':len(c),'unique_candidate_distance_eta':len(set((x['metres'],x['eta']) for x in c)),'chosen':chosen,'best_eta':min((float(x['eta']) for x in c),default=None),'opposite_direction_motorway_physical_keys':len(both),'opposite_direction_motorway_combined_metres':sum(dist[k,v] for k in both for v in by[k]),'mapped_link_refs':refs}
out['valid_certified']=r['status']=='0' and r['valid']=='1' and r['certified']=='1'
out['within_prior_validated_eta']=float(r['seconds'])<=2026.947635+0.01
out['improved_vs_full_chain_before']=float(r['seconds'])<3714.08536921
out['no_opposite_direction_motorway_keys']=not both
(d/'CANDIDATE_ORDER_ACCEPTANCE.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(out,indent=2,ensure_ascii=False))
PY
