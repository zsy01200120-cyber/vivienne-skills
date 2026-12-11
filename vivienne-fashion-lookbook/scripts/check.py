"""Offline contract checks. The fake canvas never reads a real account or uploads files."""
import json,sys,tempfile,uuid,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import canvas,lookbook
from render import timeline
class TestLookbook(unittest.TestCase):
    def test_swap(self):
        for mode,n in [('preview',3),('full',19)]:
            p=lookbook.build('demo','蓝色单肩上衣、深灰阔腿长裤','浅灰平底鞋',mode)
            self.assertEqual(len(p),n)
            self.assertTrue(all('蓝色单肩' in s['prompt'] and '长靴' not in s['prompt'] and '百褶' not in s['prompt'] for s in p.values()))
            self.assertTrue(lookbook.directional('蓝色单肩上衣'))
            self.assertFalse(lookbook.directional('酒红色圆领针织衫'))
            self.assertIn('裤脚摆动',p['A']['prompt'])
            self.assertIn('保持真实裙长',lookbook.build('demo','及踝长裙','平底鞋',mode)['A']['prompt'])
            self.assertEqual(p['angle']['refs'],['product','03','styleangle'])
            self.assertEqual(p['A']['refs'],['angle'])
        for full,total in [(False,150),(True,3251)]:
            seg,t=timeline(full,False)
            self.assertEqual(t,total)
            self.assertFalse(any(s['mirror'] for s in seg))
            self.assertEqual([s['frame'] for s in seg[:3]],[0,3,109])
            self.assertEqual(sum(s['end']-s['frame'] for s in seg),total)
            if full:self.assertEqual(len(seg[9:]),16)
    def test_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp);canvas.store(d/'reserved.job',dict(quote=6))
            self.assertEqual(canvas.guard(d,20,26),26)
            for amt,cap in [(20,25),(-1,26),(None,26),(20,None)]:
                with self.assertRaises(SystemExit):canvas.guard(d,amt,cap)
    def test_offline_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            for name in ['assets','receipts','refs']:(d/name).mkdir()
            f=d/'refs/product.png';f.write_bytes(b'product placeholder')
            plan=lookbook.build('test','黑色长裙','皮鞋','preview');plan['03']['refs']=['product']
            canvas.store(d/'plan.json',dict(project=str(uuid.uuid4()),sku='test',hashes={'product':canvas.hashlib.sha256(f.read_bytes()).hexdigest()},shots=plan))
            calls=[];uid='sample'
            def fake(args,**kw):
                cmd=' '.join(args[1:3]);calls.append(cmd)
                self.assertEqual(args[args.index('--profile')+1],'demo')
                kinds={'auth account':dict(displayName='tester',availableCredits=88,userId=uid),
                       'canvas create':dict(project={'webUrl':'offline'}),
                       'resource upload':dict(resourceId='offline'),
                       'node create':dict(node={'nodeId':'n1'}),
                       'node quote':dict(totalMaxCredits=6,items=[{}],confirmationRequired=False),
                       'node run':dict(items=[dict(submitId='s1',resources=[dict(resourceId='r1')])]),
                       'operation wait':dict(status='succeeded'),'resource download':{}}
                if cmd=='resource download':Path(args[args.index('--output')+1]).write_bytes(b'placeholder')
                return SimpleNamespace(stdout=json.dumps(dict(ok=True,data=kinds[cmd])))
            def run(op,limit='6',who='tester'):
                with patch.object(sys,'argv',['canvas.py',str(d),op,'03','--account',who,'--profile','demo','--approved-limit',limit]),patch.object(canvas.subprocess,'run',fake):
                    canvas.main()
            with self.assertRaises(SystemExit):run('submit','0')
            self.assertFalse(calls)
            with self.assertRaises(SystemExit):run('submit',who='other')
            self.assertEqual(calls,['auth account'])
            run('quote')
            uid='different'
            with self.assertRaises(SystemExit):run('submit')
            uid='sample'
            with self.assertRaises(SystemExit):run('submit','5')
            self.assertNotIn('node run',calls)
            run('submit');run('submit');run('fetch');run('fetch')
            self.assertEqual(calls.count('node run'),1)
            self.assertEqual(calls.count('resource download'),1)
            canvas.store(d/'receipts/03.job',dict(submitId='pending',quote=6))
            with self.assertRaises(SystemExit):run('submit')
            self.assertEqual(calls.count('node run'),1)
if __name__=='__main__':unittest.main()
