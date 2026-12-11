import sys, unittest,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
try:import topics
except ImportError:topics=None
class Tests(unittest.TestCase):
 def setUp(self):
  self.assertIsNotNone(topics,'topic ledger not implemented')
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.ev=self.root/'evidence.json';self.ev.write_text(json.dumps({'videos':[{'id':'1'}],'comments':[{'id':'2','video_id':'1'}]}))
  self.item=dict(id='test-1',title='标题',audience_problem='问题',deliverable='成果',fit='匹配',outline=['a','b','c'],validation='实测',novelty='首次',evidence=[{'run':str(self.ev),'video_id':'1','cid':'2'}])
 def test_add_and_duplicate(self):
  topics.add(self.root,[self.item])
  with self.assertRaises(topics.Stop):topics.add(self.root,[dict(self.item,id='test-2')])
  self.assertEqual(len(json.loads((self.root/'topics.json').read_text())['topics']),1)
 def test_missing_evidence(self):
  self.item['evidence'][0]['cid']='fake'
  with self.assertRaises(topics.Stop):topics.add(self.root,[self.item])
 def test_feedback_requires_existing_topic(self):
  with self.assertRaises(topics.Stop):topics.feedback(self.root,'missing','adopted','reason')
 def test_feedback_preserves_history(self):
  topics.add(self.root,[self.item]);topics.feedback(self.root,'test-1','adopted','want');topics.feedback(self.root,'test-1','published','user says published')
  data=json.loads((self.root/'topics.json').read_text())
  self.assertEqual(len(data['feedback']),2);self.assertEqual(data['topics'][0]['status'],'published')
if __name__=='__main__':unittest.main()
