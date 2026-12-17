#!/usr/bin/env python3
"""Run only newly constrained F20 host modes on immutable saved assets, one core each."""
import argparse,csv,hashlib,json,os,resource,shutil,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('portable',type=Path)
p.add_argument('maps',type=Path)
p.add_argument('resources',type=Path)
p.add_argument('fare',type=Path,help='existing cb6-f20-fare-261101 directory')
p.add_argument('output',type=Path)
p.add_argument('--audit',type=Path,required=True)
p.add_argument('--mode',type=int,choices=(1,2),action='append')
a=p.parse_args()
binary=(a.portable/'f19h_exit_trace').resolve()
loader=a.portable/'lib'/'ld-linux-x86-64.so.2'
if not loader.is_file():
 loader=a.portable/'ld-linux-x86-64.so.2'
if not loader.is_file(): raise SystemExit('Bundled dynamic loader missing')
cpu=min(os.sched_getaffinity(0))
env=dict(os.environ,LD_LIBRARY_PATH=str((a.portable/'lib').resolve()))
env['CB6_F20_WEIGHT_TRACE']='1'
results=[]
for mode in a.mode or (1,2):
 out=(a.output/f'mode{mode}').resolve()
 if (out/'route_summary.tsv').exists(): raise SystemExit(f'Existing route result: {out}; never repeat PASS')
 out.mkdir(parents=True,exist_ok=True)
 target=out/'cb6-f20-fare-261101'
 if not target.exists():
  shutil.copytree(a.fare,target,copy_function=os.link)
 cmd=[str(loader.resolve()),'--library-path',str((a.portable/'lib').resolve()),str(binary),str(a.maps.resolve()),str(a.resources.resolve()),str(out),str(mode),
      '43.06866','141.35076','43.9409','141.6370']
 start=time.monotonic()
 with (out/'run.log').open('w') as log:
  proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,env=env,
    preexec_fn=lambda:os.sched_setaffinity(0,{cpu}))
  _,status,usage=os.wait4(proc.pid,0)
  proc.returncode=os.waitstatus_to_exitcode(status)
 data={'mode':mode,'exit':proc.returncode,'wall_seconds':time.monotonic()-start,'peak_rss_kib':usage.ru_maxrss,'cpu':cpu}
 data['weight_trace']=[line.strip() for line in (out/'run.log').open() if line.startswith('F20_WEIGHT ')]
 summary=out/'route_summary.tsv'
 if proc.returncode==0 and summary.exists():
  data['summary']=list(csv.DictReader(summary.open(),delimiter='\t'))
  seg=out/'route_segments.tsv'
  if any(r['status']=='0' and r['valid']=='1' for r in data['summary']) and seg.exists():
   rows=list(csv.DictReader(seg.open(),delimiter='\t'))
   data['route_real_segments']=len(rows)
   data['route_real_metres']=sum(float(r['interval_metres']) for r in rows)
   data['route_real_seconds']=sum(float(r['interval_seconds']) for r in rows)
   keys={(r['region'],r['feature'],r['segment'],r['forward']) for r in rows}
   data['reverse_physical_overlap']=sum((r,f,s,'0' if d=='1' else '1') in keys for r,f,s,d in keys)//2
   with (out/'independent_audit.log').open('w') as log:
    audit=subprocess.run(['python3',str(a.audit.resolve()),str(a.fare.resolve()),
      str((a.fare/'F07R_membership.txt').resolve()),str((a.fare/'cb6_f10_fare.hpp').resolve()),str(seg)],
      stdout=log,stderr=subprocess.STDOUT)
   data['independent_audit_exit']=audit.returncode
   data['directed_path_sha256']=hashlib.sha256('\n'.join(
    f"{r['region']}\t{r['feature']}\t{r['segment']}\t{r['forward']}" for r in rows).encode()).hexdigest()
  else: data['independent_audit_exit']=None
 (out/'measurement.json').write_text(json.dumps(data,indent=2)+'\n')
 results.append(data)
(a.output/'measurements.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
# No forced ICs and no standard baseline rerun. Two newly constrained modes are
# not proof of the three-route product selection requirement.
