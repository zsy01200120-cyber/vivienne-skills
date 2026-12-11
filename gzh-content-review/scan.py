#!/usr/bin/env python3
"""内容复盘 · 第 2 步：把待分类的记录摊出来，交给模型判断

不写表，只输出候选。判断由 agent 按 SKILL.md 的口径做，写完调用 apply.py。
之所以不在脚本里调模型：口径要能随时改、要能追溯是谁判的，模型放在流程里最灵活。

用法：
  python3 scan.py            # 只看空着的字段
  python3 scan.py --preview  # 连已填的一起看，用于校验口径是否和人工一致
"""
import sys
import json
import lib


def excerpt(tok, doc, n=320):
    raw = lib.raw_content(tok, doc)
    if not raw:
        return ''
    lines = [x.strip() for x in raw.split('\n') if x.strip()]
    out, total = [], 0
    for ln in lines:
        out.append(ln)
        total += len(ln)
        if total >= n:
            break
    return ' / '.join(out)[:n]


def main():
    preview = '--preview' in sys.argv
    tok = lib.token()
    docs = lib.gw_to_doc(tok)
    recs = lib.fetch_all(tok, lib.TID_STATS)

    need, filled = [], []
    for r in recs:
        f = r['fields']
        gw = lib.text_of(f.get(lib.F_GW))
        title = lib.text_of(f.get(lib.F_TITLE))
        cur = {k: lib.text_of(f.get(k)) for k in lib.CLASSIFY_FIELDS}
        empty = [k for k, v in cur.items() if not v]
        if not empty and not preview:
            continue
        item = {
            'record_id': r['record_id'],
            '稿号': gw,
            '标题': title,
            '首发日期': lib.text_of(f.get(lib.F_DATE))[:10],
            '正文字数': lib.text_of(f.get(lib.F_CHARS)),
            '图表数': lib.text_of(f.get(lib.F_VISUALS)),
            '开头节选': excerpt(tok, docs.get(gw)) if docs.get(gw) else '',
            '当前值': cur,
            '待填空字段': empty,
        }
        (need if empty else filled).append(item)

    print(json.dumps({'待分类': need, '已填仅校验': filled if preview else []},
                     ensure_ascii=False, indent=1))
    if need:
        print('\n下一步：按 SKILL.md 的分类口径判断，然后')
        for it in need:
            print(f'  python3 apply.py {it["record_id"]} <字段> "<取值>"')
    else:
        print('\n没有待分类的字段')


if __name__ == '__main__':
    main()
