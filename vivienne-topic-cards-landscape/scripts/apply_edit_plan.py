#!/usr/bin/env python3
"""Apply reviewed frame-based keep ranges; never discovers speech boundaries."""
import argparse,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('plan',type=Path);p.add_argument('output',type=Path);p.add_argument('--captions',type=Path);p.add_argument('--ffmpeg',default='ffmpeg');p.add_argument('--preview-height',type=int);p.add_argument('--dry-run',action='store_true');a=p.parse_args()
 d=json.loads(a.plan.read_text());fps=d['fps'];clips=d['clips'];end=0;out=0;filters=[];mapped=[]
 if not a.source.is_file() or fps<=0 or not clips:p.error('Source, fps and reviewed clips are required.')
 for i,c in enumerate(clips):
  x,y=c['source_in_frame'],c['source_out_frame']
  if not isinstance(x,int) or not isinstance(y,int) or x<end or y<=x:p.error('Keep ranges must be ordered, disjoint integer frames.')
  start,stop=x/fps,y/fps;scale=f',scale=-2:{a.preview_height}' if a.preview_height else ''
  filters.extend([f'[0:v]trim=start_frame={x}:end_frame={y},setpts=PTS-STARTPTS{scale}[v{i}]',f'[0:a]atrim=start={start}:end={stop},asetpts=PTS-STARTPTS[a{i}]'])
  mapped.append(dict(source_in_frame=x,source_out_frame=y,output_in_frame=out,output_out_frame=out+y-x));end=y;out+=y-x
 filters.append(''.join(f'[v{i}][a{i}]' for i in range(len(clips)))+f'concat=n={len(clips)}:v=1:a=1[v][a]')
 cmd=[a.ffmpeg,'-n','-v','error','-i',str(a.source),'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-crf','18','-preset','fast','-c:a','aac','-b:a','192k',str(a.output)]
 if a.dry_run:print(json.dumps({'command':cmd,'mapping':mapped,'duration_frames':out}));return
 if a.output.exists():p.error('Output already exists; use a new version.')
 a.output.parent.mkdir(parents=True,exist_ok=True);subprocess.run(cmd,check=True)
 a.output.with_suffix('.mapping.json').write_text(json.dumps({'fps':fps,'duration_frames':out,'clips':mapped},indent=2))
 if a.captions:
  result=[]
  for cap in json.loads(a.captions.read_text()):
   for c in mapped:
    lo=max(cap['start_ms'],c['source_in_frame']/fps*1000);hi=min(cap['end_ms'],c['source_out_frame']/fps*1000)
    if hi>lo:
     offset=(c['output_in_frame']-c['source_in_frame'])/fps*1000
     result.append({'start_ms':round(lo+offset),'end_ms':round(hi+offset),'text':cap['text']})
  a.output.with_suffix('.captions.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print('Generated edited media and mapping. Cut listening, transcript and sync QC are still required.')
if __name__=='__main__':main()
