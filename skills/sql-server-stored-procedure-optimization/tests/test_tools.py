import pathlib,sys,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from audit_plan import audit
from compare_results import compare
NS='http://schemas.microsoft.com/sqlserver/2004/07/showplan'
def node(i,counters):
 return f'<RelOp NodeId="{i}" PhysicalOp="Index Seek" Parallel="false"><RunTimeInformation>{counters}</RunTimeInformation></RelOp>'
def c(**kw): return '<RunTimeCountersPerThread '+ ' '.join(f'{k}="{v}"' for k,v in kw.items())+'/>'
class AuditTests(unittest.TestCase):
 def test_runtime(self):
  xml=f'<?xml version="1.0" encoding="utf-16"?><ShowPlanXML xmlns="{NS}"><BatchSequence><Batch><Statements><StmtSimple StatementId="8"><QueryPlan DegreeOfParallelism="2"><QueryTimeStats CpuTime="10" ElapsedTime="5"/>'+node(1,c(ActualRowsRead=4,ActualRows=3,ActualExecutions=2)+c(ActualRowsRead=6,ActualRows=6,ActualExecutions=3))+node(2,c(ActualRows=9,ActualExecutions=1))+node(3,c(ActualRowsRead=2,ActualRows=2,ActualExecutions=1)+c(ActualRows=1,ActualExecutions=1))+node(4,c(ActualRows=0,ActualExecutions=0))+node(5,c(ActualRowsRead=2,ActualRows=2,ActualExecutions=1)+c(ActualRows=0,ActualExecutions=0))+'</QueryPlan></StmtSimple></Statements></Batch></BatchSequence></ShowPlanXML>'
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'plan.txt'
   for enc in ('utf-8','utf-16'):
    p.write_bytes(xml.encode(enc));r=audit(p);self.assertEqual(r['status_counts'],{'mismatch':1,'na':1,'incomplete':1,'not_executed':1,'equal':1});self.assertEqual(r['mismatches'][0]['delta'],1);self.assertEqual(r['mismatches'][0]['executions'],5);self.assertEqual(audit(p,['1:1'])['operator_count'],0)
 def test_bad_xml(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=pathlib.Path(tmp)/'plan.txt';p.write_text('<not-showplan/>');self.assertRaises(ValueError,audit,p)
class ResultTests(unittest.TestCase):
 def test_duplicate_and_order(self):
  def s(rows,ordered=False):return [{'columns':[{'name':'Id','sql_type':'int','nullable':True}],'rows':rows,'ordered':ordered}]
  self.assertTrue(compare(s([[1],[None],[1]]),s([[1],[1],[None]]))['equal'])
  self.assertFalse(compare(s([[1],[1]]),s([[1],[2]]))['equal'])
  self.assertFalse(compare(s([[1],[2]],True),s([[2],[1]],True))['equal'])
  self.assertFalse(compare(s([[None]]),s([['']]))['equal'])
  self.assertFalse(compare(s([]),[])['equal'])
if __name__=='__main__': unittest.main()
