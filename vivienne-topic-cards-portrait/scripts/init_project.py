#!/usr/bin/env python3
import argparse,json,shutil
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--source',required=True,type=Path);p.add_argument('--duration',required=True,type=float);p.add_argument('--captions',type=Path);a=p.parse_args()
 if a.output.exists():p.error('Output exists; choose a new directory.')
 if not a.source.is_file():p.error('Source video does not exist.')
 if a.duration<=0:p.error('Duration must be positive.')
 captions=json.loads(a.captions.read_text()) if a.captions else []
 if not isinstance(captions,list):p.error('Captions must be an array.')
 for c in captions:
  if not (isinstance(c.get('text'),str) and 0<=c['start_ms']<c['end_ms']<=a.duration*1000+34):p.error('Invalid caption text or timestamp.')
 template=Path(__file__).resolve().parents[1]/'assets/remotion-template'
 shutil.copytree(template,a.output);(a.output/'public').mkdir();shutil.copy2(a.source,a.output/'public/source.mp4')
 x=json.loads((a.output/'project.json').read_text());x['durationSeconds']=a.duration;(a.output/'project.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');(a.output/'captions.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2)+'\n')
 print(a.output.resolve());print('Scaffold created. Adapt groups, themes and module copy before rendering.')
if __name__=='__main__':main()
