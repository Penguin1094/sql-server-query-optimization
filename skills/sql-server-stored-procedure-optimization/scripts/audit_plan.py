#!/usr/bin/env python3
"""Read-only ShowPlan audit; Python 3.9+ stdlib. No database connection."""
import argparse, collections, hashlib, json, pathlib, re, xml.etree.ElementTree as ET
NS={'s':'http://schemas.microsoft.com/sqlserver/2004/07/showplan'}
def find(e,p): return e.find(p,NS)
def all_(e,p): return e.findall(p,NS)
def load(path):
    b=pathlib.Path(path).read_bytes()
    if b.startswith((b'\xff\xfe',b'\xfe\xff')): t=b.decode('utf-16')
    elif b[:2]==b'<\x00': t=b.decode('utf-16-le')
    elif b[:2]==b'\x00<': t=b.decode('utf-16-be')
    else: t=b.decode('utf-8-sig')
    if re.search(r'<!DOCTYPE|<!ENTITY',t,re.I): raise ValueError('DTD/entity not accepted')
    t=re.sub(r'^\s*<\?xml[^?]*\?>','',t,count=1)
    root=ET.fromstring(t)
    if root.tag!='{'+NS['s']+'}ShowPlanXML': raise ValueError('Not SQL Server ShowPlanXML')
    return root,hashlib.sha256(b).hexdigest()
def total(cs,k):
    return sum(int(c.get(k)) for c in cs) if cs and all(k in c.attrib for c in cs) else None
def local(e): return e.tag.rsplit('}',1)[-1]
def audit(path,exclude=()):
    root,digest=load(path); statements=[]; ops=[]
    for bi,batch in enumerate(all_(root,'s:BatchSequence/s:Batch'),1):
        for si,s in enumerate((x for x in batch.iter() if find(x,'s:QueryPlan') is not None),1):
            q=find(s,'s:QueryPlan'); key=f'{bi}:{si}'; scope='excluded' if key in exclude else 'included'; st=s.get('StatementText',''); time=find(q,'s:QueryTimeStats'); mem=find(q,'s:MemoryGrantInfo')
            # QueryPlan traversal stops at nested statement/QueryPlan boundaries.
            def walk(e):
                for c in e:
                    if local(c)=='QueryPlan' or local(c).startswith('Stmt'): continue
                    yield c; yield from walk(c)
            nodes=list(walk(q)); rels=[x for x in nodes if local(x)=='RelOp']; attrs=lambda e:dict(e.attrib) if e is not None else None
            statements.append(dict(key=key,scope=scope,id=s.get('StatementId'),parent=s.get('ParentObjectId'),text=st,query_hash=s.get('QueryHash'),plan_hash=s.get('QueryPlanHash'),dop=q.get('DegreeOfParallelism'),time=attrs(time),memory=attrs(mem),waits=[dict(x.attrib) for x in all_(q,'s:WaitStats/s:Wait')],parameters=[dict(x.attrib) for x in all_(q,'s:ParameterList/s:ColumnReference')],warnings=[dict(kind=local(x),**x.attrib) for w in nodes if local(w)=='Warnings' for x in w],hint_text_review=bool(re.search(r'\bFORCESEEK\b|\bRECOMPILE\b',st,re.I))))
            for o in rels:
                cs=all_(o,'s:RunTimeInformation/s:RunTimeCountersPerThread'); ex=total(cs,'ActualExecutions'); read=total(cs,'ActualRowsRead'); out=total(cs,'ActualRows'); active=[c for c in cs if c.get('ActualExecutions')!='0' or any(int(c.get(k,'0'))!=0 for k in ('ActualRows','ActualRowsRead'))]
                # Inactive threads may omit read counters; never impute missing active counters.
                if active and all('ActualRowsRead' in c.attrib and 'ActualRows' in c.attrib for c in active):
                    read=total(active,'ActualRowsRead'); out=total(active,'ActualRows'); status='equal' if read==out else 'mismatch'
                elif not cs: status='no_runtime'
                elif ex==0 and not active: status='not_executed'
                elif any('ActualRowsRead' in c.attrib for c in cs): status='incomplete'
                else: status='na'
                obj=[dict(x.attrib) for x in all_(o,'*/s:Object')]; pred=[x.get('ScalarString') for p in all_(o,'*/s:Predicate') for x in all_(p,'s:ScalarOperator')]; seek=[ET.tostring(x,encoding='unicode') for x in all_(o,'*/s:SeekPredicates')]; residual=[ET.tostring(x,encoding='unicode') for x in all_(o,'*/s:Residual')]; flags=[dict(x.attrib) for x in o if 'ForceSeek' in x.attrib or 'ForcedIndex' in x.attrib]
                ops.append(dict(statement=key,statement_id=s.get('StatementId'),scope=scope,node=o.get('NodeId'),physical=o.get('PhysicalOp'),logical=o.get('LogicalOp'),parallel=o.get('Parallel'),objects=obj,rows_read=read,rows_out=out,delta=read-out if status in ('equal','mismatch') else None,status=status,executions=ex,logical_reads=total(cs,'ActualLogicalReads'),physical_reads=total(cs,'ActualPhysicalReads'),read_aheads=total(cs,'ActualReadAheads'),lob_logical_reads=total(cs,'ActualLobLogicalReads'),estimate_rows=o.get('EstimateRows'),estimate_rows_read=o.get('EstimatedRowsRead'),predicate=pred,seek_predicates=seek,residual=residual,access_flags=flags))
    included=[o for o in ops if o['scope']=='included']; ss=[s for s in statements if s['scope']=='included']; counts=dict(collections.Counter(o['status'] for o in included)); sums={k:sum(int(s['time'][k]) for s in ss if s['time'] and k in s['time']) for k in ('CpuTime','ElapsedTime')}; coverage={k:sum(bool(s['time'] and k in s['time']) for s in ss) for k in sums}
    return dict(source_sha256=digest,scope_note='Included means selected audit scope, NOT automatically proven SP membership. Confirm exclusions manually.',excluded_keys=list(exclude),statement_count=len(ss),operator_count=len(included),status_counts=counts,statement_time_sums_ms=sums,timing_coverage=coverage,max_dop=max((int(s['dop']) for s in ss if s['dop']),default=None),parallel_operators=sum(o['parallel']=='true' for o in included),force_seek_operators=sum(any(f.get('ForceSeek')=='true' for f in o['access_flags']) for o in included),mismatches=[o for o in included if o['status']=='mismatch'],statements=statements,operators=ops)
def main():
    p=argparse.ArgumentParser(); p.add_argument('plan'); p.add_argument('--exclude',action='append',default=[],help='Explicit batch:statement ordinal; review scope first'); p.add_argument('-o','--output',required=True); a=p.parse_args(); result=audit(a.plan,a.exclude); pathlib.Path(a.output).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8'); print(json.dumps({k:v for k,v in result.items() if k not in ('statements','operators','mismatches')},indent=2))
if __name__=='__main__': main()
