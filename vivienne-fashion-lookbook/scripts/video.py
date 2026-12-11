from PIL import Image,ImageFont,ImageDraw
import numpy as np,cv2 as cv,subprocess as sp
def overlay(motion=False):
 im=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(im)
 if motion:
  d.rectangle((0,0,1079,239),fill='black');d.rectangle((0,1680,1079,1919),fill='black')
 def label(x,y,txt,sz,font='Arial Bold.ttf',anc='lt',alpha=245,spacing=0):
  f=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+font,sz)
  if spacing:
   w=sum(f.getlength(t) for t in txt)+(len(txt)-1)*spacing
   if anc[0]=='r':x-=w
   elif anc[0]=='m':x-=w/2
   for t in txt:
    label(x,y,t,sz,font,'lt',alpha);x+=f.getlength(t)+spacing
  else:
   if not motion:d.text((x+1,y+2),txt,font=f,anchor=anc,fill=(20,17,15,102),stroke_width=1,stroke_fill=(50,42,32,35))
   d.text((x,y),txt,font=f,anchor=anc,fill=(253,251,245,alpha))
 for y in [12,1880]:
  label(74,y,'DAILY LOOK',21,spacing=2);label(540,y,'STYLE EDIT',21,anc='mt',spacing=2);label(1006,y,'VOL. 06',21,anc='rt',spacing=2)
 label(74,56,'Daily Share',77,'SnellRoundhand.ttc')
 label(1016,1653,'AI 试穿',22,'Songti.ttc','rt',238)
 label(1016,1685,'THE LOOK',22,'Arial.ttf','rt',225,1)
 label(1016,1715,'AFTER',42,'Georgia.ttf','rt',215)
 label(1016,1761,'DARK',56,'Georgia.ttf','rt',192)
 return cv.cvtColor(np.array(im),cv.COLOR_RGBA2BGRA)
def encoder(path):
 return sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-framerate','30','-i','-','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-bf','0','-g','300','-video_track_timescale','15360',path],stdin=sp.PIPE)
