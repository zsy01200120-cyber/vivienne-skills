import sys, unittest, tempfile, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
try:
 import radar
except ImportError:
 radar=None

def page(ids,cursor=20,more=1):
 return {'code':200,'data':{'status_code':0,'comments':[{'cid':i,'text':'comment '+i} for i in ids],'cursor':cursor,'has_more':more}}
class Tests(unittest.TestCase):
 def setUp(self):
  self.assertIsNotNone(radar,'collector is not implemented')
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name)
 def test_resume_never_repeats_paid_requests(self):
  calls=[]
  def fetch(t,p): calls.append(p.copy());return page(['1','2'],more=0)
  for _ in range(2):
   with radar.Run(self.root,2,fetch) as r:
    rows,meta=r.pages('comments',{'aweme_id':'123'},'comments',5,3)
    self.assertEqual(len(rows),2)
  self.assertEqual(len(calls),1)
 def test_duplicates_stop_no_progress(self):
  def fetch(t,p):return page(['1','2'],p.get('cursor',0)+20)
  with radar.Run(self.root,10,fetch) as r:
   rows,meta=r.pages('comments',{'aweme_id':'123'},'comments',50,3)
   self.assertEqual(len(rows),2);self.assertEqual(meta['stop'],'no_progress')
 def test_request_cap_persists(self):
  with radar.Run(self.root,1,lambda t,p:page(['1'])) as r:
   rows,meta=r.pages('comments',{'aweme_id':'123'},'comments',50,3)
   self.assertEqual(meta['stop'],'budget_exhausted')
  with radar.Run(self.root,100,lambda t,p:self.fail('over budget')) as r:
   with self.assertRaises(radar.Stop):r.request('comments',{'aweme_id':'456'})
 def test_failed_call_not_replayed_or_leaked(self):
  def fail(t,p):raise RuntimeError('SECRET-KEY-EXAMPLE')
  with radar.Run(self.root,4,fail) as r:
   with self.assertRaises(radar.Stop):r.request('comments',{'aweme_id':'123'})
  self.assertNotIn('SECRET-KEY-EXAMPLE',(self.root/'state.json').read_text())
  with radar.Run(self.root,4,lambda t,p:self.fail('retry')) as r:
   with self.assertRaises(radar.Stop):r.request('comments',{'aweme_id':'123'})
 def test_402_and_schema_drift_stop(self):
  for response in [{'error':'http_error','status':402},{'code':200,'data':{'status_code':0}}]:
   with tempfile.TemporaryDirectory() as d:
    with radar.Run(Path(d),4,lambda t,p:response) as r:
     with self.assertRaises(radar.Stop):r.request('comments',{'aweme_id':'123'})
 def test_no_play_rate_or_transcript_inference(self):
  v=radar.video({'aweme_id':'123','desc':'标题','aweme_type':0,'statistics':{'play_count':0,'digg_count':2}})
  self.assertIsNone(v['plays']);self.assertEqual(v['transcript_status'],'not_collected')
 def test_reply_provenance_is_explicit(self):
  row=radar.comment({'cid':'2','text':'reply'},'1','parent')
  self.assertEqual(row['source'],'standalone_reply_endpoint')
  root=radar.comment({'cid':'3','text':'root'},'1')
  self.assertEqual(root['source'],'primary_comment_endpoint')
 def test_reject_non_douyin(self):
  with self.assertRaises(radar.Stop):radar.creator_id('https://example.com/user/abc')
 def test_lock_conflict(self):
  with radar.Run(self.root,4,lambda t,p:page([])):
   with self.assertRaises(radar.Stop):
    with radar.Run(self.root,4,lambda t,p:page([])):pass
if __name__=='__main__':unittest.main()
