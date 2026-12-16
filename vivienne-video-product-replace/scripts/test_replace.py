import json
import subprocess as sp
import tempfile
import unittest
from pathlib import Path
import replace


class TestReplace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = json.loads((Path(__file__).resolve().parents[1]/"assets/plan.json").read_text())
        self.plan = self.root/"plan.json"
        self.plan.write_text(json.dumps(self.p))

    def test_bad_plans(self):
        for change in (dict(frames=[10,51]),dict(keys=[[11,1,2,1]]),
                       dict(size=[-8,4]),dict(light=[0,0,360,220,75]),
                       dict(keys=[[10,0,0,1],[10,3,2,1]]),dict(typo=0),
                       dict(protect=[[9,11,1,1,5,5,0,0]])):
            with self.assertRaises(ValueError):
                replace.params(dict(self.p,**change),320,240,50,0)

    def test_moving_layer(self):
        def make(src, *args):
            sp.run(replace.FF+["-f","lavfi","-i",src]+list(args),cwd=self.root,check=True)
        make("color=black:s=320x240:r=25:d=2","-c:v","libx264","clip.mp4")
        make("color=black@0:s=112x80,format=rgba,drawbox=x=10:y=10:w=92:h=60:color=white:t=fill:replace=1",
             "-frames:v","1","product.png")
        out = self.root/"out"
        replace.run(self.plan,out)
        raw = sp.check_output(replace.FF+["-i",str(out/"result.mp4"),"-pix_fmt","gray","-f","rawvideo","-"])
        def y(n,x,y):
            return raw[n*320*240+y*320+x]
        self.assertEqual(len(raw),50*320*240)
        self.assertTrue(y(9,60,130)<15 and y(10,60,130)>150)
        self.assertTrue(y(39,60,130)<15 and y(39,150,130)>150 and y(40,150,130)<15)
        self.assertTrue(y(10,84,155)<15)
        with self.assertRaises(ValueError):
            replace.run(self.plan,out)


if __name__=="__main__":
    unittest.main(verbosity=2)
