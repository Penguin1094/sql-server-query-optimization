#!/usr/bin/env python3
"""Compare externally captured typed result sets. No SQL execution or type inference."""
import argparse, collections, json, pathlib, sys

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)

def load(path):
    data=json.loads(pathlib.Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or not isinstance(data.get('result_sets'),list):
        raise ValueError('Expected object with result_sets array')
    for i,s in enumerate(data['result_sets'],1):
        if not isinstance(s.get('columns'),list) or not isinstance(s.get('rows'),list) or type(s.get('ordered')) is not bool:
            raise ValueError(f'Result set {i}: columns, rows and ordered boolean required')
        for col in s['columns']:
            if not isinstance(col,dict) or not {'name','sql_type','nullable'} <= col.keys():
                raise ValueError(f'Result set {i}: column metadata incomplete')
        for row in s['rows']:
            if not isinstance(row,list) or len(row)!=len(s['columns']): raise ValueError(f'Result set {i}: invalid row width')
    return data['result_sets']

def compare(a,b):
    report={'baseline_result_sets':len(a),'candidate_result_sets':len(b),'sets':[]}
    for i,(x,y) in enumerate(zip(a,b),1):
        xx=[canonical(r) for r in x['rows']]; yy=[canonical(r) for r in y['rows']]
        cx,cy=collections.Counter(xx),collections.Counter(yy)
        metadata=x['columns']==y['columns']; ordering=x['ordered']==y['ordered']; order_equal=xx==yy if x['ordered'] and y['ordered'] else None
        removed=sum((cx-cy).values()); added=sum((cy-cx).values())
        report['sets'].append(dict(result_set=i,baseline_rows=len(xx),candidate_rows=len(yy),metadata_equal=metadata,ordering_contract_equal=ordering,removed_rows_including_duplicates=removed,added_rows_including_duplicates=added,order_equal=order_equal,equal=metadata and ordering and not removed and not added and order_equal is not False))
    report['equal']=len(a)==len(b) and all(s['equal'] for s in report['sets'])
    report['limitation']='Comparison of supplied captures only; verify their completeness, source versions, parameters, snapshot, SQL types, ordering contract, errors and side effects independently.'
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('candidate');a=p.parse_args();r=compare(load(a.baseline),load(a.candidate));print(json.dumps(r,indent=2));return 0 if r['equal'] else 1
if __name__=='__main__': sys.exit(main())
