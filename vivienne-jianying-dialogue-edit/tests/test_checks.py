import copy, importlib.util, json, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(name):
 s=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
validator=load('validate_plan');auditor=load('audit_draft')
class Checks(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  (self.root/'sound.wav').write_bytes(b'test resource only');(self.root/'video.mp4').write_bytes(b'test resource only')
  self.plan={'schema_version':1,'fps':'30/1','duration_frames':90,'segments':[{'id':'s1','source':'video.mp4','text':'test','speaker':'test','source_in_seconds':0,'source_out_seconds':3,'output_in_frame':0,'output_out_frame':90}],'pauses':[],'events':[{'id':'e1','segment_id':'s1','phrase':'重点','reason':'test fixture','semantic_group':'g1','priority':'primary','evidence':'synthetic, not listened','target_frame':3,'source_head_seconds':.1,'subtitle':{'start_frame':3,'end_frame':33,'yellow_text':'重点'},'sound':{'file':'sound.wav','source_in_seconds':0,'audible_onset_seconds':.05,'timeline_start_seconds':.05,'gain_db':0},'animation':{'name':'test','yellow_only':True,'start_frame':3,'end_frame':9},'zoom':None}]}
  self.draft={'fps':30,'duration':3000000,'materials':{'texts':[{'id':'m1','content':json.dumps({'text':'重点'})}],'audios':[{'id':'m2','path':'sound.wav'}]},'tracks':[{'type':'text','segments':[{'id':'t1','material_id':'m1','target_timerange':{'start':100000,'duration':1000000}}]},{'type':'audio','segments':[{'id':'a1','material_id':'m2','target_timerange':{'start':50000,'duration':500000},'source_timerange':{'start':0,'duration':500000},'volume':1}]}]}
  self.bindings={'events':{'e1':{'subtitle_segment_id':'t1','sound_segment_id':'a1'}}}
 def audit(self):return auditor.audit(self.plan,self.draft,self.bindings,self.root,self.root)
 def test_valid(self):
  self.assertFalse(validator.validate(self.plan,self.root)['errors']);r=self.audit();self.assertEqual(r['status'],'pass_supported_fields');self.assertEqual(r['audio_review'],'unverified');self.assertIn('zoom_keyframes',r['unverified'])
 def test_reading_boundary(self):
  self.plan['events'][0]['animation']['end_frame']=21
  self.assertFalse(validator.validate(self.plan,self.root)['errors'])
  self.plan['events'][0]['animation']['end_frame']=22
  self.assertTrue(any('0.4' in x for x in validator.validate(self.plan,self.root)['errors']))
 def test_malformed(self):
  self.assertTrue(validator.validate([],self.root)['errors']);self.plan=[];self.assertEqual(self.audit()['status'],'fail')
 def test_stale_word_mapping(self):
  self.plan['events'][0]['source_head_seconds']=.3
  self.assertTrue(any('mapping' in x for x in validator.validate(self.plan,self.root)['errors']))
 def test_native_subtitle_drift(self):
  self.draft['tracks'][0]['segments'][0]['target_timerange']['start']+=100000
  self.assertEqual(self.audit()['status'],'fail')
 def test_native_sound_drift(self):
  self.draft['tracks'][1]['segments'][0]['target_timerange']['start']+=100000
  self.assertTrue(any('sound onset' in e for e in self.audit()['errors']))
 def test_wrong_sound(self):
  (self.root/'wrong.wav').write_bytes(b'wrong');self.draft['materials']['audios'][0]['path']='wrong.wav'
  self.assertTrue(any('bytes differ' in e for e in self.audit()['errors']))
 def test_copied_resource(self):
  (self.root/'copy.wav').write_bytes((self.root/'sound.wav').read_bytes());self.draft['materials']['audios'][0]['path']='copy.wav'
  self.assertEqual(self.audit()['status'],'pass_supported_fields')
 def test_unbound(self):
  self.bindings={'events':{}};self.assertEqual(self.audit()['status'],'partial')
 def test_unknown_id(self):
  self.bindings['events']['e1']['sound_segment_id']='absent';self.assertEqual(self.audit()['status'],'fail')
 def test_speed(self):
  self.draft['tracks'][1]['segments'][0]['speed']=2;self.assertEqual(self.audit()['status'],'partial')
 def test_trimmed_onset(self):
  self.draft['tracks'][1]['segments'][0]['source_timerange']['start']=100000;self.assertTrue(any('trimmed out' in e for e in self.audit()['errors']))
 def test_muted_sound(self):
  self.draft['tracks'][1]['segments'][0]['volume']=0;self.assertEqual(self.audit()['status'],'fail')
if __name__=='__main__':unittest.main(verbosity=2)
