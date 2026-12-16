#!/usr/bin/env python3
"""Match final native ETA traces against returned route ordinal, direction and ETA."""
import csv, collections, json, math, pathlib, re, sys

def fields(line):
    return collections.defaultdict(list, {k:[v for key,v in re.findall(r'(\w+)=(\S+)',line) if key==k]
      for k,_ in re.findall(r'(\w+)=(\S+)',line)})
def single(line):
    return dict(re.findall(r'(\w+)=(\S+)',line))
def read_tsv(p):
    with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def analyze(p):
    logs=(p/'stderr.log').read_text().splitlines()
    traces=collections.defaultdict(list); candidates=[]; pairs=[]; counts=[]
    for l in logs:
        if l.startswith('F19K_ETA '):
            d=single(l); traces[d['trace']].append(d)
        elif l.startswith('F19K_CANDIDATE '):
            d=single(l); f=fields(l); d['entry_keys']=f['entry'];d['exit_keys']=f['exit'];candidates.append(d)
        elif l.startswith('F19K_PAIR '):pairs.append(single(l))
        elif l.startswith('F19K_CANDIDATE_COUNT '):counts.append(single(l))
    routes=read_tsv(p/'route_summary.tsv')
    names=read_tsv(p/'route_names.tsv')
    real=read_tsv(p/'route_segments.tsv')
    results=[]
    for route in routes:
        wanted=[r for r in names if r['route']==route['route']]
        real_wanted=[r for r in real if r['route']==route['route']]
        possibles=[]
        for trace,rows in traces.items():
            if len(rows)!=len(wanted) or not rows or rows[0]['policy']!=route['policy']:continue
            if not math.isclose(sum(float(r['total']) for r in rows),float(route['seconds']),rel_tol=1e-9,abs_tol=1e-7):continue
            okay=True
            region_ids={}
            for r,n in zip(rows,wanted):
                if r['ordinal']!=n['ordinal'] or not math.isclose(float(r['total']),float(n['interval_seconds']),rel_tol=1e-8,abs_tol=1e-6):
                    okay=False;break
                if n['real']=='1':
                    a=r['real'].split(':')
                    if r['real_valid']!='1' or a[1:] != [n['feature'],n['segment'],n['forward']]:
                        okay=False;break
                    if n['region'] in region_ids and region_ids[n['region']]!=a[0]:okay=False;break
                    region_ids[n['region']]=a[0]
            if okay:possibles.append((trace,rows,region_ids))
        out=dict(route=route,matched_trace_ids=[x[0] for x in possibles],real_rows=len(real_wanted))
        if len(possibles)==1:
            trace,rows,ids=possibles[0]
            keys=('total','movement','traffic','node','turn','crossing','uturn','ferry','remaining')
            def sums(rs):return {k:sum(float(r[k]) for r in rs) for k in keys}
            def split(rs):
                node_types=collections.defaultdict(float); right=left=0.0; num_speed_changes=0
                for r in rs:
                    node_types[r['node_type']]+=float(r['node'])
                    if int(r['turn_calls'])==1 and int(r['left_hand'])>=0:
                        is_right=(float(r['angle'])<0) if int(r['left_hand']) else (float(r['angle'])>0)
                        if is_right:right+=float(r['turn'])
                        else:left+=float(r['turn'])
                    if int(r['movement_calls'])==1 and abs(float(r['eta_speed'])-float(r['original_eta']))>1e-8:num_speed_changes+=1
                return dict(node_types=dict(node_types),right_base_seconds=right,left_base_seconds=left,changed_eta_speed_rows=num_speed_changes)
            selected_ord={r['ordinal'] for r in real_wanted}
            real_rows=[r for r in rows if r['ordinal'] in selected_ord]
            out.update(trace=trace,region_ids=ids,totals=sums(rows),real_totals=sums(real_rows),
                       components=split(rows),real_components=split(real_rows),
                       link_names=[r for r in wanted if r['is_link']=='1' and (r['name'] or r['junction_ref'])])
            with (p/f"matched_trace_{route['route']}.tsv").open('w') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0].keys()),delimiter='\t');w.writeheader();w.writerows(rows)
        results.append(out)
    return dict(routes=results,candidates=candidates,pairs=pairs,candidate_counts=counts,stderr_bytes=(p/'stderr.log').stat().st_size)
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1])
    result=analyze(p);(p/'F19K_analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    for r in result['routes']:
        print(r['route']['route'],r['matched_trace_ids'],r.get('totals'),r.get('components'))
    print('candidate records',len(result['candidates']),'pair attempts',len(result['pairs']), 'log bytes',result['stderr_bytes'])
