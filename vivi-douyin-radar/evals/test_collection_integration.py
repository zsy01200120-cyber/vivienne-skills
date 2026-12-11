import sys, unittest,tempfile,argparse,json,os
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import radar
SOURCE=Path(os.environ.get('RADAR_TEST_FIXTURES', str(Path.home()/'.local/share/vivi-douyin-radar/testing/fixtures/yiye')))
@unittest.skipUnless(SOURCE.exists(),'private real fixtures unavailable')
class Integration(unittest.TestCase):
 def test_real_pages_collect_resume_preserve_replies(self):
  calls=[]
  def fetch(kind,params):
   calls.append((kind,params))
   if kind=='posts':f=SOURCE/'posts.json'
   else:f=SOURCE/('comments-'+params['aweme_id']+'-'+str(int(params['cursor'])//20)+'.json')
   return json.loads(f.read_text())
  with tempfile.TemporaryDirectory() as root:
   args=argparse.Namespace(creator='YOUR_RESOURCE_ID-YOUR_RESOURCE_ID-shsA_aHyDAR',run=root,budget=20,videos=30,comment_videos=1,comments=50)
   with patch.object(radar,'live_client',return_value=fetch):
    radar.collect(args)
    f=Path(root)/'evidence.json';data=json.loads(f.read_text())
    self.assertEqual(len(data['videos']),16)
    self.assertEqual(len(data['comments']),43)
    self.assertEqual(len(calls),4)
    data['comments'].append({'id':'reply-existing','video_id':data['comments'][0]['video_id'],'parent_id':data['comments'][0]['id'],'text':'prior reply'})
    data['coverage']['reply:existing']={'stop':'api_no_more'}
    radar.save(f,data)
    radar.collect(args)
    self.assertEqual(len(calls),4)
    self.assertTrue(any(c['id']=='reply-existing' for c in json.loads(f.read_text())['comments']))
if __name__=='__main__':unittest.main()
