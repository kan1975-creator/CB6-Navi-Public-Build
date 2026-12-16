import csv,collections,json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])
def tsv(name):
 with (d/name).open() as f:return list(csv.DictReader(f,delimiter='\t'))
summary=tsv('route_summary.tsv')
rows=[r for r in tsv('route_segments.tsv') if r['route']=='primary']
names=[r for r in tsv('route_names.tsv') if r['route']=='primary']
dirs=collections.defaultdict(set); distance=collections.defaultdict(float)
all_dirs=collections.defaultdict(set); visits=collections.Counter()
for r in rows:
 # RoutingOptions::Motorway bit 1<<2; region is part of identity.
 k=(r['region'],r['feature'],r['segment']); direction=r['forward'];all_dirs[k].add(direction)
 if not int(r['road_options'])&4:continue
 dirs[k].add(direction);distance[k,direction]+=float(r['interval_metres']);visits[k]+=1
both=[k for k,v in dirs.items() if len(v)>1]
log=(d/'stderr.log').read_text()
candidates=[]
for line in log.splitlines():
 if line.startswith('F19K_CANDIDATE '):
  fields=collections.defaultdict(list)
  for k,v in re.findall(r'(\w+)=(\S+)',line):fields[k].append(v)
  candidates.append(dict(fields))
stats={'route':summary[0], 'motorway_physical_keys':len(dirs),'motorway_both_direction_keys':len(both),
 'motorway_both_direction_combined_metres':sum(distance[k,dr] for k in both for dr in dirs[k]),
 'motorway_any_repeated_physical_keys':sum(v>1 for v in visits.values()),
 'all_road_both_direction_keys':sum(len(v)>1 for v in all_dirs.values()),
 'road_link_refs':[{k:x[k] for k in ('ordinal','region','feature','name','junction_ref')} for x in names if x['is_link']=='1' and (x['junction_ref'] or x['name'])],
 'candidate_records':candidates,
 'synthetic_rejection_logs':[l for l in log.splitlines() if 'F19L constrained repeats rejected' in l],
 'emergency_turnaround_used':'F19L validated emergency turnaround retained' in log,
 'stderr_bytes':(d/'stderr.log').stat().st_size}
(d/'F19L_result.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in stats.items() if k!='candidate_records'},ensure_ascii=False,indent=2))
