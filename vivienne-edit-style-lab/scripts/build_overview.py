#!/usr/bin/env python3
"""Build an offline overview from PROJECT/styles.json; standard library only."""
import argparse
import html
import json
from pathlib import Path
from urllib.parse import quote


def build(root):
    root = root.resolve()
    data = json.loads((root / 'styles.json').read_text(encoding='utf-8'))
    styles = data['styles']
    if not isinstance(styles, list) or not styles:
        raise ValueError('styles must be a non-empty list')
    cards, ids = [], set()
    fields = [('rhythm', '节奏'), ('subtitles', '字幕'), ('colors', '颜色'),
              ('layout', '构图'), ('motion', '动效 / 转场'),
              ('scenario', '适用场景'), ('cost', '制作复杂度 / 缺项')]
    esc = lambda value: html.escape(str(value), quote=True)
    for i, s in enumerate(styles):
        if s['id'] in ids:
            raise ValueError('Duplicate style ID: ' + s['id'])
        ids.add(s['id'])
        for key in ['id', 'name', 'status', 'prompt'] + [k for k, _ in fields]:
            if not isinstance(s.get(key), str) or not s[key].strip():
                raise ValueError('Missing text field: ' + key)
        preview = s.get('preview')
        link = '<span>预览尚未生成</span>'
        if preview:
            rel = Path(preview)
            target = (root / rel).resolve()
            if rel.is_absolute() or not target.is_relative_to(root):
                raise ValueError('Preview must be inside project: ' + preview)
            if target.suffix.lower() not in ('.html', '.mp4', '.webm') or not target.is_file():
                raise ValueError('Preview missing or unsupported: ' + preview)
            link = '<a href="' + esc(quote(rel.as_posix(), safe='/')) + '">打开预览 →</a>'
        details = ''.join('<dt>' + label + '</dt><dd>' + esc(s[k]) + '</dd>' for k, label in fields)
        cards.append(f'<article><small>{esc(s["id"])} · {esc(s["status"])}</small><h2>{esc(s["name"])}</h2><dl>{details}</dl>{link}<details><summary>完整提示词</summary><textarea readonly id="p{i}" aria-label="{esc(s["name"])}提示词">{esc(s["prompt"])}</textarea><button data-target="p{i}">复制提示词</button></details></article>')
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>剪辑风格总览</title><style>
*{box-sizing:border-box}body{margin:0;padding:36px;background:#101b23;color:#edf4f5;font:16px/1.7 system-ui,sans-serif}main{max-width:1440px;margin:auto}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));gap:20px}article{padding:24px;border:1px solid #3c5562;border-radius:16px;background:#1a2a34}h1{font-size:36px}h2{margin:8px 0}small,a{color:#63e2df}dt{font-weight:bold;color:#a8bec8}dd{margin:0 0 12px;white-space:pre-wrap;overflow-wrap:anywhere}textarea{width:100%;height:230px;margin:12px 0;padding:12px;color:#edf4f5;background:#101b23;border:1px solid #5a7480}button{padding:10px 18px;border:0;border-radius:8px;background:#63e2df;color:#101b23;cursor:pointer}summary{cursor:pointer;margin-top:18px}#notice{min-height:28px}
</style><main><h1>''' + esc(data.get('title', '一条口播 · 六种风格')) + '</h1><p>' + esc(data.get('sample', '样段尚未指定')) + '''</p><p>比较相同口播样段，选定后回复风格 ID。复制提示词不会启动制作。</p><p id="notice" role="status"></p><section class="grid">''' + ''.join(cards) + '''</section></main><script>
document.querySelectorAll('button[data-target]').forEach(b=>b.addEventListener('click',async()=>{const t=document.getElementById(b.dataset.target);try{await navigator.clipboard.writeText(t.value);document.getElementById('notice').textContent='提示词已复制';}catch(e){t.focus();t.select();document.getElementById('notice').textContent='请按 Command+C 或 Ctrl+C 复制选中的提示词';}}));
</script></html>'''
    output = root / 'index.html'
    output.write_text(page, encoding='utf-8')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    args = parser.parse_args()
    print(build(args.project))
