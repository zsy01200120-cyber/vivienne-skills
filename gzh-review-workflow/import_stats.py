#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公众号后台导出的数据 → 回填飞书审稿台账

方案 1（半自动）：你在公众号后台「数据 → 内容分析 → 已通知内容 → 导出」拿到 Excel，
跑这个脚本，按「成品链接 / 标题 + 发布日期」匹配台账记录，把阅读、在看、点赞、分享、收藏写回去。

用法：
    python3 import_stats.py stats.xlsx              # 只预览，不写
    python3 import_stats.py stats.xlsx --commit     # 真写
    python3 import_stats.py stats.csv --commit
    python3 import_stats.py stats.xlsx --date 2026-12-07   # 指定采集时间（默认现在）

零第三方依赖：xlsx 用 zipfile + xml 自己解，csv 用标准库。
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy_api as A  # noqa: E402

BASE = 'YOUR_VALUE'
TID = 'YOUR_RESOURCE_ID'

NUM_FIELDS = ['阅读次数', '阅读人数', '在看', '点赞', '分享', '收藏']
COLLECT_FIELD = '数据采集时间'

# 列名识别规则：按顺序匹配，先命中先用
# 中文列名来自公众号后台导出；英文列名来自 wx_stats.py / 各类接口导出的 CSV
COL_RULES = [
    ('title', [r'title', r'标题', r'文章名', r'内容标题']),
    ('link', [r'url', r'链接', r'^link$']),
    ('pubdate', [r'发布日期', r'发表时间', r'发文时间', r'发布时间', r'^日期$', r'^时间$',
                 r'^ref_date$', r'published']),
    ('阅读人数', [r'阅读.{0,2}人数', r'阅读用户', r'read_user']),
    ('阅读次数', [r'阅读.{0,2}次数', r'阅读.{0,2}量', r'^阅读$', r'read_count']),
    ('在看', [r'在看', r'好看', r'推荐数', r'zaikan']),
    ('点赞', [r'点赞', r'^赞$', r'赞数', r'like']),
    ('分享', [r'分享.{0,2}次数', r'分享.{0,2}数', r'转发', r'^分享$', r'share']),
    ('收藏', [r'收藏', r'collection']),
]


# ---------------- xlsx（零依赖） ----------------

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
NS_R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def _shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist():
        return []
    root = ET.fromstring(z.read('xl/sharedStrings.xml'))
    out = []
    for si in root.findall(f'{NS}si'):
        out.append(''.join(t.text or '' for t in si.iter(f'{NS}t')))
    return out


def _first_sheet_path(z):
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    sheets = wb.find(f'{NS}sheets')
    if sheets is None or not len(sheets):
        return 'xl/worksheets/sheet1.xml'
    rid = sheets[0].get(f'{NS_R}id')
    if 'xl/_rels/workbook.xml.rels' in z.namelist():
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        for rel in rels:
            if rel.get('Id') == rid:
                tgt = rel.get('Target').lstrip('/')
                return tgt if tgt.startswith('xl/') else 'xl/' + tgt
    return 'xl/worksheets/sheet1.xml'


def _col_index(ref):
    m = re.match(r'([A-Z]+)', ref)
    n = 0
    for ch in m.group(1):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def read_xlsx(path):
    with zipfile.ZipFile(path) as z:
        shared = _shared_strings(z)
        root = ET.fromstring(z.read(_first_sheet_path(z)))
        rows = []
        for row in root.iter(f'{NS}row'):
            cells = {}
            for c in row.findall(f'{NS}c'):
                ref = c.get('r') or ''
                t = c.get('t')
                if t == 'inlineStr':
                    val = ''.join(x.text or '' for x in c.iter(f'{NS}t'))
                else:
                    v = c.find(f'{NS}v')
                    val = v.text if v is not None else ''
                    if t == 's' and val != '':
                        val = shared[int(val)]
                cells[_col_index(ref)] = val
            if cells:
                width = max(cells) + 1
                rows.append([cells.get(i, '') for i in range(width)])
        return rows


def read_csv(path):
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            with open(path, newline='', encoding=enc) as f:
                return [r for r in csv.reader(f)]
        except UnicodeDecodeError:
            continue
    raise SystemExit('CSV 编码无法识别，请在 Excel 里另存为「CSV UTF-8」')


# ---------------- 解析与匹配 ----------------

PUNCT = '，。！？、：；\u201c\u201d\u2018\u2019（）()[]【】|｜-—·:,.!?"\'~'


def norm(s):
    s = str(s or '').strip()
    s = re.sub(r'[\s\u200b]+', '', s)
    s = s.translate({ord(ch): None for ch in PUNCT})
    return s.lower()


def find_header(rows):
    best = None
    for i, row in enumerate(rows[:15]):
        hits = 0
        for cell in row:
            c = str(cell)
            for _, pats in COL_RULES:
                if any(re.search(p, c, re.I) for p in pats):
                    hits += 1
                    break
        if hits >= 2 and (best is None or hits > best[1]):
            best = (i, hits)
    if not best:
        raise SystemExit('没找到表头行（前 15 行里没有标题/阅读这类列），请把表格前几行发我看看')
    return best[0]


def map_columns(header):
    idx = {}
    used = set()
    for key, pats in COL_RULES:
        for j, cell in enumerate(header):
            if j in used:
                continue
            c = str(cell).strip()
            if any(re.search(p, c, re.I) for p in pats):
                idx[key] = j
                used.add(j)
                break
    return idx


def to_int(v):
    if v is None or v == '':
        return None
    s = str(v).replace(',', '').replace('，', '').strip()
    m = re.search(r'-?\d+(\.\d+)?', s)
    return int(float(m.group())) if m else None


def parse_date(v):
    if v is None or v == '':
        return None
    s = str(v).strip()
    if re.fullmatch(r'\d{5}(\.\d+)?', s):  # Excel 日期序列号
        d = dt.datetime(1899, 12, 30) + dt.timedelta(days=float(s))
        return d.date()
    m = re.search(r'(20\d{2})[-/年.](\d{1,2})[-/月.](\d{1,2})', s)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def sn_of(url):
    m = re.search(r'/s/([A-Za-z0-9_\-]+)', str(url or ''))
    return m.group(1) if m else None


def text_of(v):
    if isinstance(v, list):
        return ''.join(x.get('text', '') for x in v if isinstance(x, dict)).strip()
    return str(v or '').strip()


def fetch_records(tok):
    out, pt = [], None
    while True:
        p = f'/open-apis/bitable/v1/apps/{BASE}/tables/{TID}/records?page_size=100'
        if pt:
            p += '&page_token=' + pt
        r = A.http('GET', p, tok)
        out += r.get('items', [])
        pt = r.get('page_token')
        if not r.get('has_more'):
            break
    return out


def match(rows, recs):
    """返回 [(record, metrics, how)]"""
    by_sn, by_title = {}, []
    for it in recs:
        f = it['fields']
        link = f.get('成品链接（公众号）')
        url = link.get('link') if isinstance(link, dict) else text_of(link)
        title = text_of(f.get('稿件标题'))
        pub = f.get('实际发布时间')
        pubd = dt.date.fromtimestamp(pub / 1000) if pub else None
        if sn_of(url):
            by_sn[sn_of(url)] = it
        by_title.append((norm(title), it, pubd))

    out, misses = [], []
    for row in rows:
        title = row.get('title')
        m = {'row': row, 'rec': None, 'how': ''}
        sn = sn_of(row.get('link'))
        if sn and sn in by_sn:
            m['rec'], m['how'] = by_sn[sn], '链接 sn'
        else:
            nt = norm(title)
            if nt:
                for cand, it, pubd in by_title:
                    if nt == cand:
                        m['rec'], m['how'] = it, '标题全等'
                        break
                if not m['rec']:
                    for cand, it, pubd in by_title:
                        if cand and nt and (nt in cand or cand in nt) and min(len(nt), len(cand)) >= 6:
                            m['rec'], m['how'] = it, '标题包含'
                            break
        if not m['rec']:
            misses.append(row)
        else:
            out.append(m)
    return out, misses


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--commit', action='store_true', help='真写；不加只预览')
    ap.add_argument('--date', default=None, help='采集日期 YYYY-MM-DD，默认今天')
    ap.add_argument('--allow-frozen', action='store_true', help='发货超过 30 天也照样写')
    a = ap.parse_args()

    if a.file.lower().endswith('.xls'):
        from import_review import load_grid
        rows, _ = load_grid(a.file)
    elif a.file.lower().endswith(('.xlsx', '.xlsm')):
        rows = read_xlsx(a.file)
    else:
        rows = read_csv(a.file)
    hi = find_header(rows)
    header = rows[hi]
    idx = map_columns(header)
    print(f'表头在第 {hi + 1} 行，识别到列：')
    for k, j in idx.items():
        print(f'  {k:<6} ← 第 {j + 1} 列「{header[j]}」')
    missing = [k for k in ('title',) if k not in idx]
    if missing:
        raise SystemExit('缺标题列，无法匹配。把表头发我看看')

    data = []
    for raw in rows[hi + 1:]:
        def g(key):
            j = idx.get(key)
            return raw[j] if j is not None and j < len(raw) else ''
        row = {'title': g('title'), 'link': g('link'),
               'pubdate': parse_date(g('pubdate'))}
        for k in NUM_FIELDS:
            row[k] = to_int(g(k))
        if not row['title'] or all(row[k] is None for k in NUM_FIELDS):
            continue
        data.append(row)
    print(f'\n读到 {len(data)} 行有效数据')

    aid, sec = A.load_cred()
    tok, _ = A.get_token(aid, sec)
    recs = fetch_records(tok)
    hits, misses = match(data, recs)

    today = dt.date.today()
    collect = a.date or today.isoformat()
    stamp = int(dt.datetime.strptime(collect, '%Y-%m-%d').replace(
        hour=23, minute=0).timestamp() * 1000)

    print('\n匹配结果：')
    payloads = []
    for m in hits:
        f = m['rec']['fields']
        title = text_of(f.get('稿件标题'))
        pub = f.get('实际发布时间')
        frozen = pub and (today - dt.date.fromtimestamp(pub / 1000)).days > 30
        flag = '  ⚠️ 已超 30 天窗口' if frozen and not a.allow_frozen else ''
        vals = {k: m['row'][k] for k in NUM_FIELDS if m['row'][k] is not None}
        print(f"  ✓ {title[:26]:<28} {m['how']:<5} " +
              ' '.join(f'{k}{v}' for k, v in vals.items()) + flag)
        if frozen and not a.allow_frozen:
            continue
        payloads.append((m['rec']['record_id'], vals))

    for r in misses:
        print(f"  ✗ 台账里没有对应记录：{r['title'][:40]}")

    if not payloads:
        print('\n没有可写的行。')
        return 0

    if not a.commit:
        print(f'\n预览模式：将写 {len(payloads)} 条，采集时间 {collect}。加 --commit 执行。')
        return 0

    ok = 0
    for rid, vals in payloads:
        body = {'fields': dict(vals, **{COLLECT_FIELD: stamp})}
        try:
            A.http('PUT', f'/open-apis/bitable/v1/apps/{BASE}/tables/{TID}/records/{rid}', tok, body)
            ok += 1
        except A.ApiError as e:
            print(f'  FAIL {rid} {e.code} {e.msg[:100]}')
    print(f'\n已写入 {ok}/{len(payloads)} 条，采集时间 {collect}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
