#!/usr/bin/env python3
"""内容复盘 · 第 1 步：内容侧特征自动填充

算「篇幅（字）」和「图表数」，从飞书文档直接数，不需要公众号任何权限。

口径（固定，不要临时改，否则跨月不可比）：
  篇幅（字）= 正文字符数，去掉所有空白；含小标题、图片说明，不含链接地址
  图表数    = 图片块 + 图表块；表格不计（表格是数据，不是视觉锚点）

用法：
  python3 features.py            # 只看，不写
  python3 features.py --write    # 只填空字段，已有值不覆盖
  python3 features.py --write --force   # 连已有值一起重算（口径变更时才用）
"""
import sys
import lib

IMG, CHART, TABLE = 27, 34, 31


def measure(tok, doc):
    raw = lib.raw_content(tok, doc)
    if raw is None:
        return None, None
    chars = len([c for c in raw if not c.isspace()])
    bl = lib.blocks(tok, doc)
    n_img = sum(1 for b in bl if b.get('block_type') == IMG)
    n_chart = sum(1 for b in bl if b.get('block_type') == CHART)
    return chars, n_img + n_chart


def main():
    write = '--write' in sys.argv
    force = '--force' in sys.argv
    tok = lib.token()
    docs = lib.gw_to_doc(tok)
    recs = lib.fetch_all(tok, lib.TID_STATS)

    todo, skipped, failed = [], 0, []
    for r in recs:
        f = r['fields']
        gw = lib.text_of(f.get(lib.F_GW))
        title = lib.text_of(f.get(lib.F_TITLE))
        doc = docs.get(gw)
        if not doc:
            failed.append((gw, title, '审稿台账里找不到该稿号或无文档链接'))
            continue
        chars, visuals = measure(tok, doc)
        if chars is None:
            failed.append((gw, title, '读不到文档正文'))
            continue

        cur_c = lib.text_of(f.get(lib.F_CHARS))
        cur_v = lib.text_of(f.get(lib.F_VISUALS))
        patch = {}
        if force or not cur_c:
            patch[lib.F_CHARS] = float(chars)
        if force or not cur_v:
            patch[lib.F_VISUALS] = float(visuals)
        if not patch:
            skipped += 1
            print(f'  跳过 {gw} {title}（已有 字数={cur_c} 图表={cur_v}）')
            continue
        todo.append((r['record_id'], gw, title, patch, chars, visuals))

    print(f'\n可填 {len(todo)} 条 / 跳过 {skipped} 条 / 失败 {len(failed)} 条')
    for rid, gw, title, patch, chars, visuals in todo:
        print(f'  {"写入" if write else "预览"} {gw} {title}: 字数 {chars}, 图表 {visuals}')
        if write:
            lib.update(tok, lib.TID_STATS, rid, patch)
    for gw, title, why in failed:
        print(f'  失败 {gw} {title}: {why}')
    if not write and todo:
        print('\n以上为预览，加 --write 才真正写表')


if __name__ == '__main__':
    main()
