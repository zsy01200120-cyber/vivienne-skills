"""Render offline in a fresh edit subdirectory. No external side effects."""
import argparse,subprocess as sp,os,json,sys
from pathlib import Path
import numpy as np,cv2 as cv
from scipy.interpolate import PchipInterpolator
from video import overlay,encoder
from beat import score
from lookbook import directional
ROOT=Path(__file__).resolve().parents[1]
cv.setNumThreads(3)
def check(ok,msg):
    if not ok:raise SystemExit(msg)
def ff(*args):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-y',*map(str,args)])
def timeline(full,flip):
    seg=json.loads((ROOT/'references/timing.json').read_text())
    if not full:
        seg=seg[:3]
        for n in (1,2):
            seg[n]['take']='A'
        seg[1]['points']=[[3,0],[109,86]]
        seg[2]['points']=[[109,86],[150,119]]
    total=3251 if full else 150
    for i,s in enumerate(seg):
        s['end']=seg[i+1]['frame'] if i+1<len(seg) else total
        s['mirror']=bool(flip and 'take' in s and i%2==0)
        s['asset']=s['take']+'.mp4' if 'take'in s else ('03.png' if i==0 else f'{i-8:02}.png')
    return seg,total
def read_take(file):
    cap=cv.VideoCapture(str(file));frames=[];motion=[];gray=None
    while True:
        ok,x=cap.read()
        if not ok:break
        h,w=x.shape[:2]
        check(abs(w/h-.75)<.025,'动作源应为 3:4，请先核对素材，禁止拉伸衣服')
        x=cv.resize(x,(1080,1440),interpolation=cv.INTER_AREA)
        g=cv.resize(cv.cvtColor(x[920:],cv.COLOR_BGR2GRAY),(180,88))
        motion.append(0 if gray is None else float(cv.absdiff(g,gray).mean()));gray=g
        frames.append(x)
        check(len(frames)<340,'动作源超出预期长度')
    cap.release()
    check(len(frames)>=80 and np.mean(motion)>.28,'动作素材过短或近似静止，先检查')
    return frames,np.array(motion)
class Smooth:
    def __init__(self):
        y,x=np.mgrid[:1440,:1080].astype('float32');self.grid=np.dstack([x,y])
        self.flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.last=None
    def at(self,frames,t):
        i=int(t);r=float(t-i);x=frames[i]
        if r<.08 or i+1==len(frames):return x
        y=frames[i+1]
        if r>.92:return y
        if self.last!=i:
            a,b=[cv.resize(cv.cvtColor(z,cv.COLOR_BGR2GRAY),(360,480),interpolation=cv.INTER_AREA) for z in (x,y)]
            self.f,self.b=[cv.resize(self.flow.calc(u,v,None),(1080,1440))*3 for u,v in [(a,b),(b,a)]]
            self.last=i
        def rem(z,m,u):return cv.remap(z,self.grid-m*u,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        return cv.addWeighted(rem(x,self.f,r),1-r,rem(y,self.b,1-r),r,0)
def render_segment(i,s,frames,energy):
    moving=frames is not None
    ov=overlay(moving);frame=cv.cvtColor(ov,cv.COLOR_BGRA2BGR)
    count=s['end']-s['frame']
    if moving:
        pts=np.array(s['points'],float);pts[:,1]*=(len(frames)-1)/120
        # Snap each interior cue to a nearby peak in lower-frame motion without inverting time.
        for j in range(1,len(pts)-1):
            center=pts[j,1];radius=min(3,int(min(abs(center-pts[j-1,1]),abs(center-pts[j+1,1]))*.36))
            if radius:
                a=round(center)-radius;b=round(center)+radius+1
                pts[j,1]=a+int(energy[a:b].argmax())
        s['mapped']=pts.tolist()
        ts=PchipInterpolator(*pts.T)(np.arange(s['frame'],s['end'])).clip(0,len(frames)-1)
        smooth=Smooth()
        al=ov[1640:1680,870:1040,3:]/255
    else:
        x=cv.imread(str(Path('../../assets')/s['asset']))
        check(x is not None and abs(x.shape[1]/x.shape[0]-9/16)<.02,'正面图和定格图需要 9:16')
        x=cv.resize(x,(1080,1920),interpolation=cv.INTER_AREA)
        a=ov[:,:,3:]/255;frame=np.round(frame*a+x*(1-a)).astype('uint8')
    out=encoder(f'clips/{i:02}.mp4')
    for j in range(count):
        if moving:
            x=smooth.at(frames,ts[j])
            frame[240:1680]=cv.flip(x,1) if s['mirror'] else x
            tile=frame[1640:1680,870:1040];tile[:]=tile*(1-al)+ov[1640:1680,870:1040,:3]*al
        if j==min(23,count-1):cv.imwrite(f'checks/{i:02}.jpg',frame)
        out.stdin.write(frame.tobytes())
    out.stdin.close();check(out.wait()==0,'分段编码异常')
def verify(total,seg):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,duration','-of','json','lookbook.mp4']))
    v,a=info['streams']
    check((v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1080,1920,'30/1',total),'输出规格异常')
    check(a['codec_type']=='audio' and abs(float(a['duration'])-total/30)<.04,'音频时长不符')
    audio=np.frombuffer(ff('-i','lookbook.mp4','-vn','-ac',1,'-ar',8000,'-f','f32le','-'),'<f4')
    check(audio.std()>.0001,'静音轨')
    buf=ff('-i','lookbook.mp4','-an','-vf','scale=90:160:flags=area','-pix_fmt','gray','-f','rawvideo','-')
    frames=np.frombuffer(buf,np.uint8).reshape(total,160,90)
    stats=[]
    for i,s in enumerate(seg):
        x=frames[s['frame']:s['end']].astype('float32')
        diff=np.abs(np.diff(x,axis=0)).mean((1,2))
        stats.append([i,float(diff.mean()),float(diff.max())])
        if 'take' in s:check(diff.mean()>.12,'动作段近似静止')
        else:check(diff.max()<1.0,'静帧意外移动')
    info['mean_and_peak_delta']=stats
    Path('checks/report.json').write_text(json.dumps(info,indent=2))
    samples=[3,28,58,88,108,109,128,148]
    if total>150:samples+=[s['frame']+28 for s in seg[9:]]
    thumbs=np.vstack([np.hstack([frames[j] for j in samples[k:k+8]]) for k in range(0,len(samples),8)])
    cv.imwrite('checks/cuts.jpg',thumbs)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('job',type=Path)
    ap.add_argument('--name',default='v1');ap.add_argument('--no-mirror',action='store_true');ap.add_argument('--music',type=Path)
    a=ap.parse_args();job=a.job.resolve();music=a.music.resolve() if a.music else None
    check(a.name not in ('','.','..') and Path(a.name).name==a.name,'版本名需为单一目录名')
    plan=json.loads((job/'plan.json').read_text());full=plan['mode']=='full';seg,total=timeline(full,not (a.no_mirror or directional(plan.get('garment',''))) and plan.get('mirror',True))
    for s in seg:check((job/'assets'/s['asset']).is_file(),'缺少 '+s['asset'])
    dest=job/'edit'/a.name;dest.mkdir(parents=True,exist_ok=False);os.chdir(dest)
    Path('checks').mkdir();Path('clips').mkdir()
    for source in [None,'A','B']:
        seq=[(i,s) for i,s in enumerate(seg) if s.get('take')==source]
        if not seq:continue
        frames,energy=read_take(job/'assets'/(source+'.mp4')) if source else (None,None)
        for i,s in seq:render_segment(i,s,frames,energy)
        del frames
    Path('edl.json').write_text(json.dumps(seg,indent=2,ensure_ascii=False))
    Path('list.txt').write_text(''.join(f"file 'clips/{i:02}.mp4'\n" for i in range(len(seg))))
    dur=total/30
    if not music:score('guide.wav',dur);music='guide.wav'
    ff('-f','concat','-safe',0,'-i','list.txt','-i',music,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-af',f'atrim=duration={dur},afade=t=in:d=0.03,afade=t=out:st={dur-.03}:d=0.03','-movflags','+faststart','lookbook.mp4')
    verify(total,seg);print(dest/'lookbook.mp4')
if __name__=='__main__':main()
