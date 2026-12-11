import unittest,tempfile,pathlib,json
import radar
class Regression(unittest.TestCase):
 def test_terminal_null_is_empty(self):
  self.assertEqual(radar.validate('comments',{'code':200,'data':{'status_code':0,'comments':None,'has_more':0}})['comments'],[])
 def test_nonterminal_null_still_fails(self):
  with self.assertRaises(radar.Stop):radar.validate('comments',{'code':200,'data':{'status_code':0,'comments':None,'has_more':1}})
 def test_missing_comments_still_fails(self):
  with self.assertRaises(radar.Stop):radar.validate('comments',{'code':200,'data':{'status_code':0,'has_more':0}})
 def test_diagnostic_and_no_retry(self):
  calls=[]
  with tempfile.TemporaryDirectory() as tmp:
   def client(*args):calls.append(1);return {'code':400,'data':{'unexpected':None},'api_key':'secret'}
   with radar.Run(tmp,2,client) as run:
    with self.assertRaises(radar.Stop):run.request('comments',{'aweme_id':'1'})
    with self.assertRaises(radar.Stop):run.request('comments',{'aweme_id':'1'})
   self.assertEqual(len(calls),1)
   files=list((pathlib.Path(tmp)/'diagnostics').glob('*.json'));self.assertEqual(len(files),1)
   s=files[0].read_text();self.assertNotIn('secret',s);self.assertIn('unexpected',s)
 def test_real_filtered_detail_does_not_halt(self):
  response=json.loads((pathlib.Path(__file__).parent/'filtered-detail.json').read_text())
  with tempfile.TemporaryDirectory() as tmp:
   with radar.Run(tmp,2,lambda *a:response) as run:
    d=run.request('detail',{'share_url':'https://www.douyin.com/video/7677930628776237937'})
    self.assertEqual(d['detail_status'],'unavailable')
    self.assertEqual(d['filter_list'][0]['reason'],7)
    self.assertEqual(next(iter(run.state['requests'].values()))['status'],'success')
 def test_plural_detail(self):
  d=radar.validate('detail',{'code':200,'data':{'status_code':0,'aweme_details':[{'aweme_id':'123'}]}})
  self.assertEqual(d['aweme_details'][0]['aweme_id'],'123')
 def test_unknown_detail_fails(self):
  with self.assertRaises(radar.Stop):radar.validate('detail',{'code':200,'data':{'status_code':0,'weird':[]}})
if __name__=='__main__':unittest.main()
