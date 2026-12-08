#!/usr/bin/env python3
"""Compare selected scope totals; not an automatic acceptance verdict."""
import argparse,json,pathlib,collections
p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('candidate');a=p.parse_args()
b,c=[json.loads(pathlib.Path(x).read_text(encoding='utf-8')) for x in (a.baseline,a.candidate)]
for label,r in [('baseline',b),('candidate',c)]:
 print(label, 'scope exclusions:',r['excluded_keys'],'counts:',r['status_counts'],'DOP:',r['max_dop'],'FORCESEEK:',r['force_seek_operators'],'times:',r['statement_time_sums_ms'],'coverage:',r['timing_coverage'],'/',r['statement_count'])
 for o in r['mismatches']: print(' MISMATCH',o['statement'],o['node'],o['physical'],o['rows_read'],o['rows_out'],o['objects'])
for k,v in b['statement_time_sums_ms'].items():
 n=c['statement_time_sums_ms'][k];print(k, v,'->',n,'delta',n-v, 'pct',round((n-v)/v*100,2) if v else 'N/A')
# Match identical normalized text only; duplicates and changed statements require manual mapping.
def groups(r):
 d=collections.defaultdict(list)
 for s in r['statements']:
  if s['scope']=='included': d[' '.join(s['text'].split())].append(s)
 return d
x,y=groups(b),groups(c)
for k in x.keys() & y.keys():
 if len(x[k])==len(y[k])==1:
  u,v=x[k][0],y[k][0];print('MATCH',u['key'],v['key'],u['time'],v['time'],k[:100])
print('Unmatched/ambiguous baseline:',[s['key'] for k,g in x.items() if len(g)!=1 or len(y.get(k,[]))!=1 for s in g]);print('Unmatched/ambiguous candidate:',[s['key'] for k,g in y.items() if len(g)!=1 or len(x.get(k,[]))!=1 for s in g]);print('Review changed statements, parameters, data/cache/client, scope, warnings, IO and correctness manually. No performance or equivalence guarantee.')
