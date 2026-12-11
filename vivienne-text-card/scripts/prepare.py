#!/usr/bin/env python3
"""Prepare an offline text-card page with supplied UTF-8 text."""
import argparse
import json
import re
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--text-file', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
text = a.text_file.read_text(encoding='utf-8')
if not text.strip():
    p.error('正文不能为空')
html = (Path(__file__).resolve().parents[1] / 'assets/template.html').read_text(encoding='utf-8')
value = json.dumps(text, ensure_ascii=True).replace('<', '\\u003c')
html, count = re.subn(r'^const SAMPLE = .*?;$', lambda _: 'const SAMPLE = ' + value + ';', html, count=1, flags=re.M)
if count != 1:
    raise RuntimeError('Template SAMPLE entry missing')
# Generated pages always begin with the supplied text, while retaining saved identity settings.
html = html.replace("$('text').value = state.text ?? SAMPLE;", "state.text = SAMPLE; $('text').value = SAMPLE;")
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(html, encoding='utf-8')
print(a.output.resolve())
