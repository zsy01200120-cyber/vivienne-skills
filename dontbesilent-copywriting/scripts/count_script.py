#!/usr/bin/env python3
"""Count a body-only UTF-8 script; estimates are not measured durations."""
import argparse,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('file',type=Path,help='纯口播正文UTF-8文件，不含标题与说明')
a=p.parse_args()
n=len(re.findall(r'[\u4e00-\u9fff]|[A-Za-z0-9]+',a.file.read_text(encoding='utf-8')))
print(json.dumps({'count':n,'count_rule':'汉字各1，连续英文或数字各1，标点空白不计','estimated_seconds':[round(n/300*60),round(n/240*60)],'basis':'假设每分钟240—300字词；不是实测，不含录屏等待'},ensure_ascii=False))
