"""Replace mixed audio with a separately preserved clean voice track."""
import argparse,json,subprocess
from pathlib import Path

def duration(p):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video',required=True,type=Path)
    p.add_argument('--voice',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    if not a.video.is_file() or not a.voice.is_file():p.error('Input file missing')
    if a.output.exists():p.error('Choose a new output; existing files are preserved')
    v=duration(a.video);d=duration(a.voice)
    if abs(v-d)>.15:p.error('Video and clean voice durations differ by more than 0.15s; align before muxing')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['ffmpeg','-v','error','-n','-i',str(a.video),'-i',str(a.voice),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(v),'-movflags','+faststart',str(a.output)],check=True)
    print(json.dumps({'output':str(a.output),'duration':duration(a.output),'audio':'provided clean voice only'}))
if __name__=='__main__':main()
