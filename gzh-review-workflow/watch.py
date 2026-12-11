#!/usr/bin/env python3
"""审稿意见自动生成 · 第 1 步：扫描
比对每条稿件记录的文档内容与上次基线，找出「刚推进环节」且正文有变化的记录，
输出需要概括的事件。真正写回意见由 agent 概括后调用 apply.py 完成。

用法：
  python3 watch.py           # 扫描并输出待处理事件(JSON)
  python3 watch.py --init    # 只建基线，不产生事件
"""
import sys, os, json, difflib
sys.path.insert(0, '/path/to/home/.workbuddy/skills/gzh-review-workflow')
import deploy_api as A

BASE = 'YOUR_VALUE'
TID = 'YOUR_RESOURCE_ID'
STATE = '/path/to/home/.workbuddy/state/gzh_doc_snapshots.json'

# 环节 -> 该写哪一档意见（到达这个环节，说明上一档刚审完）
STAGE_TO_OPINION = {
    '待二审': ('一审意见', '一审'),
    '待三审': ('二审意见', '二审'),
    '待发布': ('三审意见', '三审'),
}


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE, encoding='utf-8'))
    return {}


def save_state(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def fetch_all(tok, path):
    out, pt = [], None
    while True:
        p = path + ('&page_token=' + pt if pt else '')
        d = A.http('GET', p, tok)
        out += d.get('items', [])
        pt = d.get('page_token')
        if not d.get('has_more'):
            break
    return out


def doc_token_of(fields):
    v = fields.get('原文链接（飞书文档）')
    if isinstance(v, dict):
        v = v.get('link') or v.get('text')
    elif isinstance(v, list) and v:
        v = v[0].get('link') or v[0].get('text')
    if not isinstance(v, str):
        return None
    for seg in v.rstrip('/').split('/'):
        if len(seg) == 27 and seg[0].isalpha():
            return seg
    return v.rstrip('/').split('/')[-1] or None


def stage_of(fields):
    v = fields.get('当前环节')
    if isinstance(v, list) and v and isinstance(v[0], dict):
        return v[0].get('name')
    return v


def raw_text(tok, doc):
    try:
        d = A.http_raw('GET', f'/open-apis/docx/v1/documents/{doc}/raw_content', tok)
        return (d.get('data') or {}).get('content') or ''
    except Exception:
        return None


def split_para(text):
    return [p.strip() for p in (text or '').split('\n') if p.strip()]


def diff_paras(old, new):
    a, b = split_para(old), split_para(new)
    added, removed = [], []
    for line in difflib.ndiff(a, b):
        if line.startswith('+ '):
            added.append(line[2:])
        elif line.startswith('- '):
            removed.append(line[2:])
    return added, removed


def opinion_text(v):
    """意见字段当前内容（人工写过的识别用）"""
    if isinstance(v, list):
        return ''.join(x.get('text', '') for x in v if isinstance(x, dict)).strip()
    if isinstance(v, str):
        return v.strip()
    return ''


def main():
    aid, sec = A.load_cred()
    tok, _ = A.get_token(aid, sec)
    state = load_state()
    recs = fetch_all(tok, f'/open-apis/bitable/v1/apps/{BASE}/tables/{TID}/records?page_size=100')
    events, boot = [], []
    skipped = []

    for r in recs:
        rid = r['record_id']
        f = r['fields']
        doc = doc_token_of(f)
        stage = stage_of(f)
        if not doc or not stage:
            continue
        text = raw_text(tok, doc)
        if text is None:
            continue
        snap = state.get(rid)

        if snap is None or snap.get('doc') != doc:
            state[rid] = {'doc': doc, 'content': text, 'stage': stage}
            boot.append({'record_id': rid, 'stage': stage})
            continue

        if snap.get('stage') == stage:
            continue  # 同一环节内的修改不算，等推进后再比

        added, removed = diff_paras(snap.get('content'), text)
        rule = STAGE_TO_OPINION.get(stage)
        filled = opinion_text(f.get(rule[0])) if rule else ''
        if rule and filled:
            # 人工已经写了意见，兜底不再插手
            skipped.append({'record_id': rid, 'field': rule[0],
                            'stage_to': stage, 'existing': filled[:40]})
        elif rule and (added or removed):
            events.append({
                'record_id': rid,
                'title': f.get('稿件标题') or '',
                'stage_from': snap.get('stage'),
                'stage_to': stage,
                'field': rule[0],
                'who': rule[1],
                'added': added[:12],
                'removed': removed[:12],
                'added_n': len(added),
                'removed_n': len(removed),
            })
        # 无论有没有变化，推进即换基线
        state[rid] = {'doc': doc, 'content': text, 'stage': stage}

    save_state(state)
    print(json.dumps({'boot': boot, 'events': events, 'skipped': skipped},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
