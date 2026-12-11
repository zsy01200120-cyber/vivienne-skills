import copy,json,tempfile,unittest,wave
from pathlib import Path
from unittest.mock import patch
import av
import vivienne as v

class RuntimeTest(unittest.TestCase):
    def test_build_install_and_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);video=root/'synthetic.mp4'
            with av.open(str(video),'w') as out:
                stream=out.add_stream('mpeg4',rate=30);stream.width=64;stream.height=96;stream.pix_fmt='yuv420p'
                for i in range(150):
                    frame=av.VideoFrame(64,96,'yuv420p')
                    for plane in frame.planes:plane.update(bytes(plane.buffer_size))
                    for packet in stream.encode(frame):out.mux(packet)
                for packet in stream.encode():out.mux(packet)
            snd=root/'click.wav'
            with wave.open(str(snd),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\0\0'*16000)
            font=root/'test.otf';font.write_bytes(b'synthetic-not-a-real-font');anim=root/'animation';anim.mkdir();(anim/'effect.json').write_text('{}')
            def seg(mid):return {'id':'s','material_id':mid,'clip':{'scale':{'x':1,'y':1},'transform':{'x':0,'y':0}},'extra_material_refs':[]}
            ref={'platform':{'os':'mac','device_id':'synthetic'},'materials':{'videos':[{'id':'v'}],'texts':[{'id':'t'}],'audios':[{'id':'a'}],'material_animations':[{'id':'fx','animations':[{'name':'发光汇聚','path':str(anim)}]}]},'tracks':[{'type':t,'id':t,'segments':[seg(mid)]} for t,mid in [('video','v'),('text','t'),('audio','a')]]}
            v.write(root/'reference.json',ref);(root/'drafts').mkdir();v.write(root/'drafts/root_meta_info.json',{'all_draft_store':[]})
            c={'reference':str(root/'reference.json'),'font':str(font),'draft_root':str(root/'drafts'),'sounds':{'打响指声':{'path':str(snd),'audible_onset_s':0}},'animations':{'发光汇聚':{'path':str(anim)}}}
            plan=v.read(Path(__file__).parents[1]/'plan.example.json');out=root/'built'
            report=v.build(c,video,plan,out,'Demo');self.assertEqual(report['duration'],4)
            d=v.read(out/'draft_content.json');self.assertEqual(d['canvas_config']['width'],64);self.assertEqual(len(d['tracks'][0]['segments']),2)
            self.assertEqual(d['tracks'][0]['segments'][0]['common_keyframes'][0]['keyframe_list'][1]['time_offset'],66667)
            with self.assertRaises(ValueError):v.build(c,video,plan,out,'Demo')
            bad=copy.deepcopy(plan);bad['captions'][1][0]=.5
            with self.assertRaises(ValueError):v.build(c,video,bad,root/'bad','Bad')
            with patch.object(v,'editor_closed'):
                result=v.install(c,out);installed=v.read(Path(result['installed'])/'draft_info.json')
                self.assertTrue(Path(result['registry_backup']).exists())
                txt=json.loads(installed['materials']['texts'][0]['content']);self.assertIn('/Demo/Resources/',txt['styles'][0]['font']['path'])
                self.assertTrue(Path(installed['materials']['videos'][0]['path']).is_file())
                with self.assertRaises(ValueError):v.install(c,out)
            with patch.object(v.platform,'system',return_value='Darwin'),patch.object(v.subprocess,'run') as run:
                run.return_value.returncode=0;run.return_value.stdout='/Applications/JianyingPro.app/Contents/MacOS/VideoFusion-macOS\n'
                with self.assertRaises(ValueError):v.editor_closed()
if __name__=='__main__':unittest.main()
