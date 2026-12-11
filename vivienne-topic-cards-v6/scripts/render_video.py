#!/usr/bin/env python3
import argparse,json,shutil,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('project',type=Path);p.add_argument('--source',required=True,type=Path);p.add_argument('--browser',type=Path);p.add_argument('--ffmpeg',default='ffmpeg');p.add_argument('--dry-run',action='store_true');a=p.parse_args()
 h=a.project.resolve();source=a.source.resolve();cfg=json.loads((h/'project.json').read_text());cli=h/'node_modules/@remotion/cli/remotion-cli.js'
 if not source.is_file():p.error('Source does not exist.')
 ffmpeg=shutil.which(a.ffmpeg)
 if not a.dry_run and (not cli.is_file() or not ffmpeg):p.error('Install project npm dependencies and make FFmpeg available.')
 out=h/'out';out.mkdir(exist_ok=True)
 for composition,name in [('Clean','clean'),('Subtitled','subtitled')]:
  raw=out/f'{name}-encoded.mp4';final=out/f'{name}.mp4'
  if raw.exists() or final.exists():p.error('Output exists. Use a new output project or rename existing output before retrying.')
  cmd=['node',str(cli),'render','index.tsx',composition,str(raw),'--codec=h264','--crf=18','--concurrency=2','--timeout=120000']
  if a.browser:cmd+=['--browser-executable='+str(a.browser.resolve())]
  mux=[ffmpeg or a.ffmpeg,'-n','-v','error','-i',str(raw),'-i',str(source),'-map','0:v:0','-map','1:a:0?','-c','copy','-t',str(cfg['durationSeconds']),'-movflags','+faststart',str(final)]
  if a.dry_run:print(json.dumps([cmd,mux],ensure_ascii=False));continue
  subprocess.run(cmd,cwd=h,check=True);subprocess.run(mux,cwd=h,check=True)
 print('Render commands prepared.' if a.dry_run else 'Rendered. Final MP4 QC is still required; rendering alone is not validation.')
if __name__=='__main__':main()
