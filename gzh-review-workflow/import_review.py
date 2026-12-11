#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""import_review.py —— 公众号后台导出 → 飞书「内容复盘」表

支持三种输入：
  1. 趋势概况导出（.xls / .xlsx，一张 sheet 里横向并排多张表）
  2. 内容分析单篇明细（.xlsx / .csv）
  3. 任何带「标题 + 阅读人数」的表格

用法：
  python3 import_review.py 导出文件.xls            # 预览，不写表
  python3 import_review.py 导出文件.xls --commit   # 真写

匹配优先级：稿号 > 标题全等 > 标题包含（≥6 字，且首发日期差 ≤5 天）
只写这五列：阅读人数 / 分享人数 / 收藏 / 数据来源 / 统计区间
绝不触碰「复盘备注」（人工填写）
"""
import argparse
import datetime as dt
import json
import re
import sys

import import_stats as S

BASE = 'YOUR_VALUE'
TID_REVIEW = 'YOUR_VALUE'      # 内容复盘

# ---------- 列名识别 ----------
# 顺序即优先级：先命中的先占位（如「阅读人数占比」必须先于「阅读人数」）
KEYS = [
    ('title',     [r'内容标题', r'^标题$', r'文章名', r'标题']),
    ('channel',   [r'渠道']),
    ('date',      [r'日期']),
    ('ratio',     [r'占比']),
    ('jump',      [r'跳转']),
    ('posts',     [r'发表篇数', r'篇数']),
    ('collect',   [r'收藏']),
    ('share',     [r'分享.{0,2}人数', r'分享.{0,2}次数', r'转发', r'^分享$']),
    ('read_user', [r'阅读.{0,2}人数', r'阅读.{0,2}次数', r'阅读.{0,2}量', r'^阅读$']),
    ('zaikan',    [r'在看']),
    ('like',      [r'点赞']),
    ('comment',   [r'留言', r'评论']),
]


def classify(head):
    """单列 → key（按 KEYS 优先级）"""
    h = str(head).strip()
    if not h:
        return None
    for key, pats in KEYS:
        if any(re.search(p, h) for p in pats):
            return key
    return None


def contig_runs(row):
    """一行里连续非空单元格的区段 [(start, end), ...]"""
    runs, start = [], None
    for j, v in enumerate(row):
        empty = str(v).strip() == ''
        if not empty and start is None:
            start = j
        elif empty and start is not None:
            runs.append((start, j - 1))
            start = None
    if start is not None:
        runs.append((start, len(row) - 1))
    return [r for r in runs if r[1] > r[0]]        # 至少两列


def find_blocks(rows):
    """找出所有表头块。返回 [{row, start, end, colmap, kind}]"""
    blocks = []
    for ri, row in enumerate(rows):
        for s, e in contig_runs(row):
            colmap = {}
            for j in range(s, e + 1):
                k = classify(row[j])
                if k and k not in colmap:
                    colmap[k] = j
            if len(colmap) < 2:
                continue
            if not ('title' in colmap or 'channel' in colmap or 'date' in colmap):
                continue
            if 'title' in colmap:
                kind = 'article'
            elif 'channel' in colmap:
                kind = 'daily_channel'
            else:
                kind = 'daily_account'
            blocks.append({'row': ri, 'start': s, 'end': e,
                           'colmap': colmap, 'kind': kind,
                           'heads': [str(row[j]).strip() for j in range(s, e + 1)]})
    return blocks


def read_block(rows, blk):
    """读块内数据行，遇整行为空即止"""
    out = []
    for raw in rows[blk['row'] + 1:]:
        span = [raw[j] if j < len(raw) else '' for j in range(blk['start'], blk['end'] + 1)]
        if all(str(v).strip() == '' for v in span):
            break
        out.append(raw)
    return out


# ---------- 取值 ----------
def parse_d(v):
    """日期：8 位数字 20261201 / 2026-12-01 / Excel 序列号"""
    n = S.to_int(v)
    if isinstance(n, int) and 19000101 <= n <= 29991231:
        s = str(n)
        return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    return S.parse_date(v)


def cell(raw, colmap, key):
    j = colmap.get(key)
    return raw[j] if j is not None and j < len(raw) else ''


# ---------- 主流程 ----------
def load_grid(path):
    p = path.lower()
    if p.endswith('.xls'):
        try:
            import xlrd
        except ImportError:
            raise SystemExit('读 .xls 需要 xlrd：\n'
                             '  python3 -m pip install --user xlrd\n'
                             '或在 Excel/WPS 里「另存为 .xlsx」再发我，一样能读')
        book = xlrd.open_workbook(path)
        sh = book.sheets()[0]
        rows = []
        for r in range(sh.nrows):
            row = []
            for c in range(sh.ncols):
                cell_ = sh.cell(r, c)
                v = cell_.value
                if cell_.ctype == 3:            # 日期
                    try:
                        v = dt.datetime(*xlrd.xldate_as_tuple(v, book.datemode)[:3])
                    except Exception:
                        pass
                if isinstance(v, float) and v == int(v):
                    v = int(v)
                if isinstance(v, dt.datetime):
                    v = v.strftime('%Y-%m-%d')
                row.append('' if v is None else str(v))
            rows.append(row)
        return rows, book.sheet_names()[0]
    if p.endswith(('.xlsx', '.xlsm')):
        return S.read_xlsx(path), 'Sheet1'
    return S.read_csv(path), 'CSV'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--commit', action='store_true', help='真写；不加只预览')
    ap.add_argument('--table', default=TID_REVIEW, help='目标表 id，默认内容复盘')
    ap.add_argument('--json', default=None, help='顺带把解析结果存成 JSON')
    a = ap.parse_args()

    rows, sheet = load_grid(a.file)
    print(f'读入「{a.file.split("/")[-1]}」 工作表「{sheet}」 {len(rows)} 行')

    blocks = find_blocks(rows)
    if not blocks:
        raise SystemExit('没认出表头。把表格前 5 行发我看看')

    articles, daily = {}, {}
    all_dates = []          # 按天表的日期 → 决定「统计区间」
    art_dates = []          # 文章首发日，仅作兜底
    for blk in blocks:
        data = read_block(rows, blk)
        print(f"  块 @第{blk['row'] + 1}行 {blk['kind']:<13} "
              f"列：{'/'.join(blk['heads'])}  数据 {len(data)} 行")
        if blk['kind'] == 'article':
            for raw in data:
                title = S.text_of(cell(raw, blk['colmap'], 'title')).strip()
                if not title:
                    continue
                d = parse_d(cell(raw, blk['colmap'], 'date'))
                ch = str(cell(raw, blk['colmap'], 'channel')).strip() or '全部'
                n = S.to_int(cell(raw, blk['colmap'], 'read_user'))
                if d:
                    art_dates.append(d)
                articles.setdefault((S.norm(title), d), {
                    'title': title, 'date': d, 'channels': {}})
                if n is not None:
                    articles[(S.norm(title), d)]['channels'][ch] = n
        elif blk['kind'] == 'daily_account':
            for raw in data:
                d = parse_d(cell(raw, blk['colmap'], 'date'))
                if not d:
                    continue
                all_dates.append(d)
                daily[d] = {
                    'share': S.to_int(cell(raw, blk['colmap'], 'share')),
                    'collect': S.to_int(cell(raw, blk['colmap'], 'collect')),
                    'jump': S.to_int(cell(raw, blk['colmap'], 'jump')),
                }
        else:
            for raw in data:
                d = parse_d(cell(raw, blk['colmap'], 'date'))
                if d:
                    all_dates.append(d)

    # 每篇文章取阅读人数：优先「全部」渠道，否则各渠道相加
    arts = []
    for (_, d), v in articles.items():
        ch = v['channels']
        if '全部' in ch:
            n, how = ch['全部'], '全部渠道'
        elif ch:
            n, how = sum(x for x in ch.values() if x), f'{len(ch)} 个渠道相加'
        else:
            n, how = None, '无数据'
        arts.append({'title': v['title'], 'date': d, 'read_user': n, 'how': how})
    arts.sort(key=lambda x: (x['date'] or dt.date.min), reverse=True)

    if not arts:
        raise SystemExit('没读到任何文章行')
    span_dates = all_dates or art_dates
    span = ''
    if span_dates:
        span = f'{min(span_dates)} ~ {max(span_dates)}'

    print(f'\n解析出 {len(arts)} 篇，账号日级数据 {len(daily)} 天'
          + (f'，统计区间 {span}' if span else ''))
    print(f"{'标题':<34}{'首发':<12}{'阅读人数':>8}  取法")
    for x in arts:
        print(f"{(x['title'] or '')[:32]:<34}{str(x['date'] or '-'):<12}"
              f"{str(x['read_user']):>8}  {x['how']}")

    # ---- 匹配台账 ----
    import deploy_api as A
    aid, sec = A.load_cred()
    tok, _ = A.get_token(aid, sec)
    recs = fetch_records(tok, a.table)
    by_code = {}
    by_title = {}
    for it in recs:
        f = it['fields']
        code = S.text_of(f.get('稿号')).strip()
        title = S.text_of(f.get('稿件标题')).strip()
        if code:
            by_code[code] = it
        if title:
            by_title[S.norm(title)] = it

    hits, misses = [], []
    for x in arts:
        rec, why = None, ''
        n = S.norm(x['title'])
        if n in by_title:
            rec, why = by_title[n], '标题全等'
        else:
            cands = []
            for k, it in by_title.items():
                if len(n) >= 6 and len(k) >= 6 and (n in k or k in n):
                    rd = it['fields'].get('首发日期')
                    if rd and x['date']:
                        gap = abs((dt.date.fromtimestamp(rd / 1000) - x['date']).days)
                        if gap > 5:
                            continue
                    cands.append(it)
            if len(cands) == 1:
                rec, why = cands[0], '标题包含'
            elif len(cands) > 1:
                misses.append((x, f'标题命中 {len(cands)} 条，无法确定'))
                continue
        if rec:
            hits.append((x, rec, why))
        else:
            misses.append((x, '复盘表里没有对应记录'))

    print(f'\n匹配结果：命中 {len(hits)}，未命中 {len(misses)}')
    for x, rec, why in hits:
        f = rec['fields']
        print(f"  ✓ {x['title'][:26]:<28} → {S.text_of(f.get('稿号'))}  [{why}] 阅读人数 {x['read_user']}")
    for x, why in misses:
        print(f"  ✗ {x['title'][:26]:<28} {why}")

    if not hits:
        return 2

    # ---- 组装写入 ----
    src = f'公众号后台导出（{span}）｜阅读人数为篇级；分享/收藏为账号日级' if span \
        else '公众号后台导出｜阅读人数为篇级'
    payloads = []
    for x, rec, why in hits:
        d = x['date']
        fields = {'阅读人数': x['read_user'],
                  '数据来源': src,
                  '统计区间': span or None}
        day = daily.get(d) if d else None
        if day:
            if day['share'] is not None:
                fields['分享人数'] = day['share']
            if day['collect'] is not None:
                fields['收藏'] = day['collect']
        if not rec['fields'].get('首发日期') and d:
            fields['首发日期'] = int(dt.datetime(d.year, d.month, d.day).timestamp() * 1000)
        payloads.append((rec['record_id'], S.text_of(rec['fields'].get('稿号')), fields))

    if a.json:
        json.dump({'span': span, 'articles': arts,
                   'payloads': payloads}, open(a.json, 'w'), ensure_ascii=False, indent=1, default=str)
        print(f'\n已存 {a.json}')

    if not a.commit:
        print('\n预览模式，未写表。确认无误后加 --commit')
        return 0

    for rid, code, fields in payloads:
        A.http('PUT', f'/open-apis/bitable/v1/apps/{BASE}/tables/{a.table}/records/{rid}',
               tok, {'fields': fields})
        print(f'  ✓ 写入 {code} {fields.get("阅读人数")}')
    print(f'\n已写入 {len(payloads)} 条')
    return 0


def fetch_records(tok, table):
    out, pt = [], None
    while True:
        url = f'/open-apis/bitable/v1/apps/{BASE}/tables/{table}/records?page_size=100'
        if pt:
            url += f'&page_token={pt}'
        import deploy_api as A
        r = A.http('GET', url, tok)
        out += r.get('items', [])
        if not r.get('has_more'):
            return out
        pt = r.get('page_token')


if __name__ == '__main__':
    sys.exit(main())
