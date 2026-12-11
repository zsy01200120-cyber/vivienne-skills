#!/usr/bin/env python3
"""内容复盘 · 数据导入：公众号后台导出文件 -> 复盘表

默认 dry-run：只匹配、只打印，不写表。加 --write 才写。
默认只填空字段；发布 7 天内的稿子允许刷新（数字还在涨），7 天后冻结。

目录约定：
  ~/WorkBuddy/gzh-stats/inbox/   导出的 xlsx / csv 丢这里
  ~/WorkBuddy/gzh-stats/done/    处理完自动挪过来
  ~/WorkBuddy/gzh-stats/failed/  认不出列或整表失败，挪这里并附 .why

用法：
  python3 import_stats.py                 # 扫描 + 预览
  python3 import_stats.py --write         # 扫描 + 写入 + 归档
"""
import os
import re
import csv
import sys
import json
import shutil
import zipfile
import datetime
from xml.etree import ElementTree as ET

import lib

HOME = os.path.expanduser('~/WorkBuddy/gzh-stats')
INBOX = os.path.join(HOME, 'inbox')
DONE = os.path.join(HOME, 'done')
FAILED = os.path.join(HOME, 'failed')

# 表头关键词 -> 字段。按顺序匹配，先命中先用，避免「分享人数」被「分享」误吃
HEADER_MAP = [
    ('标题', '__title__'),
    ('送达', lib.F_DELIVER),
    ('图文阅读人数', lib.F_READ),
    ('阅读人数', lib.F_READ),
    ('阅读量', lib.F_READ),
    ('分享次数', lib.F_SHARE),
    ('分享人数', lib.F_SHARE),
    ('在看', lib.F_WOW),
    ('点赞', lib.F_LIKE),
    ('留言', lib.F_COMMENT),
    ('发布时间', '__date__'),
    ('发布日期', '__date__'),
    ('日期', '__date__'),
]

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def col_index(ref):
    letters = re.match(r'([A-Z]+)', ref).group(1)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def read_xlsx(path):
    """零依赖 xlsx 读取，只取第一个 sheet。返回 [[cell, ...], ...]"""
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        root = ET.fromstring(z.read('xl/sharedStrings.xml'))
        for si in root.findall(f'{NS}si'):
            shared.append(''.join(t.text or '' for t in si.iter(f'{NS}t')))
    sheets = sorted(n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml$', n))
    if not sheets:
        raise ValueError('文件里没有工作表')
    root = ET.fromstring(z.read(sheets[0]))
    rows = []
    for row in root.iter(f'{NS}row'):
        cells = {}
        for c in row.findall(f'{NS}c'):
            idx = col_index(c.get('r'))
            t = c.get('t')
            v = c.find(f'{NS}v')
            isv = c.find(f'{NS}is')
            if t == 's' and v is not None:
                val = shared[int(v.text)]
            elif t == 'inlineStr' and isv is not None:
                val = ''.join(x.text or '' for x in isv.iter(f'{NS}t'))
            else:
                val = v.text if v is not None else ''
            cells[idx] = val
        if cells:
            width = max(cells) + 1
            rows.append([cells.get(i, '') for i in range(width)])
    return rows


def read_csv(path):
    for enc in ('utf-8-sig', 'gbk', 'utf-8'):
        try:
            with open(path, encoding=enc, newline='') as fh:
                return [row for row in csv.reader(fh)]
        except UnicodeDecodeError:
            continue
    raise ValueError('编码识别失败')


def parse_rows(rows):
    """定位表头行，返回 (列映射, 数据行)"""
    for hi, row in enumerate(rows[:10]):
        joined = ''.join(str(c) for c in row)
        if '标题' not in joined:
            continue
        cmap = {}
        for ci, cell in enumerate(row):
            text = str(cell).strip()
            for kw, field in HEADER_MAP:
                if kw in text and field not in cmap.values():
                    cmap[ci] = field
                    break
        if '__title__' in cmap.values() and lib.F_READ in cmap.values():
            return cmap, rows[hi + 1:]
    return None, []


def norm_title(s):
    return re.sub(r'[\s\u3000，。！？、：；""''（）()《》—·|^-]+', '', str(s or '')).lower()


def field_date(fields, name):
    """日期字段可能是毫秒时间戳，也可能是字符串"""
    v = fields.get(name)
    if isinstance(v, (int, float)):
        return datetime.date.fromtimestamp(v / 1000)
    return parse_date(lib.text_of(v))


def to_num(s):
    s = str(s).replace(',', '').replace('，', '').strip()
    m = re.search(r'-?\d+(\.\d+)?', s)
    return float(m.group()) if m else None


def parse_date(s):
    s = str(s).strip()
    if not s:
        return None
    if re.fullmatch(r'\d{13}', s):
        return datetime.date.fromtimestamp(int(s) / 1000)
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d', '%Y/%m/%d', '%Y%m%d'):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def main():
    write = '--write' in sys.argv
    for d in (INBOX, DONE, FAILED):
        os.makedirs(d, exist_ok=True)

    files = [f for f in sorted(os.listdir(INBOX)) if f.lower().endswith(('.xlsx', '.csv')) and not f.startswith('~$')]
    if not files:
        print(f'inbox 是空的：{INBOX}')
        print('把公众号后台导出的 xlsx/csv 放进来再跑一次')
        return 0

    tok = lib.token()
    recs = lib.fetch_all(tok, lib.TID_STATS)
    by_title = {}
    for r in recs:
        by_title.setdefault(norm_title(lib.text_of(r['fields'].get(lib.F_TITLE))), []).append(r)

    for fname in files:
        path = os.path.join(INBOX, fname)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        print(f'\n扫描 {fname}')
        try:
            rows = read_xlsx(path) if fname.lower().endswith('.xlsx') else read_csv(path)
            cmap, data = parse_rows(rows)
            if not cmap:
                raise ValueError('找不到表头：需要至少包含「标题」和「阅读」两列')
        except Exception as e:
            why = str(e)
            print(f'  ⚠ 解析失败：{why}')
            if write:
                shutil.move(path, os.path.join(FAILED, f'{fname}.{stamp}'))
                open(os.path.join(FAILED, f'{fname}.{stamp}.why'), 'w', encoding='utf-8').write(why)
            continue

        print(f'  读到 {len(data)} 行，列映射：' + ', '.join(f'{v}<-第{k+1}列' for k, v in sorted(cmap.items())))

        ok, skip, miss, changed = [], [], [], 0
        today = datetime.date.today()
        for row in data:
            def cell(field):
                for ci, f in cmap.items():
                    if f == field:
                        return row[ci] if ci < len(row) else ''
                return ''

            title = str(cell('__title__')).strip()
            if not title:
                continue
            cands = by_title.get(norm_title(title))
            if not cands or len(cands) > 1:
                rdate = parse_date(cell('__date__'))
                near = []
                if rdate:
                    for r in recs:
                        rd = field_date(r['fields'], lib.F_DATE)
                        if rd and abs((rd - rdate).days) <= 1:
                            near.append(r)
                if len(near) != 1:
                    miss.append(title)
                    continue
                cands = near
            rec = cands[0]
            f = rec['fields']
            gw = lib.text_of(f.get(lib.F_GW))

            patch, kept = {}, []
            rdate = field_date(f, lib.F_DATE) or parse_date(cell('__date__'))
            fresh = bool(rdate and (today - rdate).days <= 7)
            for field in lib.METRIC_FIELDS:
                val = cell(field)
                num = to_num(val) if val != '' else None
                if num is None:
                    continue
                if lib.text_of(f.get(field)) and not fresh:
                    kept.append(field)
                    continue
                patch[field] = num
            if not patch:
                skip.append((gw, title, kept))
                continue
            ok.append((gw, title, patch, kept))
            changed += 1
            if write:
                lib.update(tok, lib.TID_STATS, rec['record_id'], patch)

        tag = '' if write else '（预览，未写表）'
        print(f'  ✅ 可写 {len(ok)} 篇{tag}')
        for gw, title, patch, kept in ok:
            brief = '  '.join(f'{k}{int(v)}' for k, v in patch.items())
            print(f'     {gw} {title}: {brief}')
            if kept:
                print(f'        保留原值（已冻结）：{"、".join(kept)}')
        if skip:
            print(f'  ⏭ 跳过 {len(skip)} 篇（无可写或已冻结）')
            for gw, title, kept in skip:
                print(f'     {gw} {title}' + (f'：{"、".join(kept)} 已有值' if kept else ''))
        if miss:
            print(f'  ⚠ 未匹配 {len(miss)} 行')
            for t in miss:
                print(f'     {t}')

        if write:
            shutil.move(path, os.path.join(DONE, f'{os.path.splitext(fname)[0]}.{stamp}{os.path.splitext(fname)[1]}'))
            print(f'  文件已归档 → done/')

    if not write:
        print('\n以上为预览，加 --write 才写表并归档')
    return 0


if __name__ == '__main__':
    sys.exit(main())
