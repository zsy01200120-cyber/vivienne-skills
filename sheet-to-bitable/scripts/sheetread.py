#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sheetread.py —— 把各种表格读成二维字符串网格，并自动切出「表头块」

为什么需要切块：
企业里导出的 Excel 经常在一张 sheet 里横向并排好几张表（比如微信公众号后台的
「数据趋势概况」就是一屏放三张表，用空列隔开，三个表头都在第 3 行）。
如果只认「第一行是表头」，读出来全是错的。所以这里按「连续非空单元格区段」切块，
每块各自认表头、各自读数据。

支持：.xls（需要 xlrd）、.xlsx/.xlsm（标准库解压）、.csv/.tsv（自动识别编码）
"""
import csv
import datetime as dt
import os
import re
import zipfile
import xml.etree.ElementTree as ET

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
NS_R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


# ---------------- 读取 ----------------
def _xlsx_shared(z):
    if 'xl/sharedStrings.xml' not in z.namelist():
        return []
    root = ET.fromstring(z.read('xl/sharedStrings.xml'))
    return [''.join(t.text or '' for t in si.iter(f'{NS}t'))
            for si in root.findall(f'{NS}si')]


def _xlsx_first_sheet(z, want=None):
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    sheets = wb.find(f'{NS}sheets')
    names, targets = [], []
    if sheets is not None:
        rels = {}
        if 'xl/_rels/workbook.xml.rels' in z.namelist():
            for rel in ET.fromstring(z.read('xl/_rels/workbook.xml.rels')):
                rels[rel.get('Id')] = rel.get('Target').lstrip('/')
        for sh in sheets:
            names.append(sh.get('name'))
            tgt = rels.get(sh.get(f'{NS_R}id'), 'xl/worksheets/sheet1.xml')
            targets.append(tgt if tgt.startswith('xl/') else 'xl/' + tgt)
    if not targets:
        return ['Sheet1'], ['xl/worksheets/sheet1.xml']
    if want:
        for i, n in enumerate(names):
            if n == want:
                return names, [targets[i]]
    return names, [targets[0]]


def _col(ref):
    m = re.match(r'([A-Z]+)', ref or '')
    n = 0
    for ch in m.group(1) if m else 'A':
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _read_xlsx(path, sheet=None):
    with zipfile.ZipFile(path) as z:
        shared = _xlsx_shared(z)
        names, targets = _xlsx_first_sheet(z, sheet)
        root = ET.fromstring(z.read(targets[0]))
        rows = []
        for row in root.iter(f'{NS}row'):
            cells = {}
            for c in row.findall(f'{NS}c'):
                t = c.get('t')
                if t == 'inlineStr':
                    val = ''.join(x.text or '' for x in c.iter(f'{NS}t'))
                else:
                    v = c.find(f'{NS}v')
                    val = v.text if v is not None else ''
                    if t == 's' and val != '':
                        try:
                            val = shared[int(val)]
                        except (ValueError, IndexError):
                            pass
                cells[_col(c.get('r'))] = val
            if cells:
                rows.append([cells.get(i, '') for i in range(max(cells) + 1)])
        return rows, names, names[0] if names else 'Sheet1'


def _read_xls(path, sheet=None):
    try:
        import xlrd
    except ImportError:
        raise SystemExit(
            '读 .xls 需要 xlrd：\n'
            '    python3 -m pip install --user xlrd\n'
            '或在 Excel / WPS 里「另存为 .xlsx」，就不需要装任何东西')
    book = xlrd.open_workbook(path)
    names = book.sheet_names()
    sh = book.sheet_by_name(sheet) if sheet in names else book.sheets()[0]
    rows = []
    for r in range(sh.nrows):
        row = []
        for c in range(sh.ncols):
            cell = sh.cell(r, c)
            v = cell.value
            if cell.ctype == 3:
                try:
                    v = dt.datetime(*xlrd.xldate_as_tuple(v, book.datemode)[:3]).strftime('%Y-%m-%d')
                except Exception:
                    pass
            elif cell.ctype == 4:
                v = bool(v)
            if isinstance(v, float) and v == int(v):
                v = int(v)
            row.append('' if v is None else str(v))
        rows.append(row)
    return rows, names, sh.name


def _read_csv(path):
    for enc in ('utf-8-sig', 'gb18030', 'utf-16'):
        try:
            with open(path, newline='', encoding=enc) as f:
                sample = f.read(4096)
                f.seek(0)
                delim = '\t' if (sample.count('\t') > sample.count(',')) else ','
                return [r for r in csv.reader(f, delimiter=delim)], ['CSV'], 'CSV'
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise SystemExit('CSV 编码认不出来，请在 Excel 里另存为「CSV UTF-8」再试')


def read_grid(path, sheet=None):
    p = path.lower()
    if p.endswith('.xls'):
        return _read_xls(path, sheet)
    if p.endswith(('.xlsx', '.xlsm')):
        return _read_xlsx(path, sheet)
    if p.endswith(('.csv', '.tsv', '.txt')):
        return _read_csv(path)
    raise SystemExit(f'不认识的格式：{os.path.basename(path)}（支持 .xls/.xlsx/.csv）')


# ---------------- 切块 ----------------
def _numeric(s):
    s = str(s).strip().replace(',', '').replace('，', '').replace('%', '').replace('+', '')
    if s == '':
        return True
    try:
        float(s)
        return True
    except ValueError:
        return False


def contig_runs(row):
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
    return [r for r in runs if r[1] > r[0]]


def split_blocks(rows, max_header_scan=30):
    """返回 [{header_row, start, end, headers, data}]，data 是行的列表（原值）"""
    blocks, consumed = [], set()
    for ri, row in enumerate(rows[:max_header_scan]):
        if ri in consumed:
            continue
        for s, e in contig_runs(row):
            heads = [str(row[j]).strip() for j in range(s, e + 1)]
            if len(heads) < 2:
                continue
            text_ratio = sum(1 for h in heads if not h.replace('.', '').isdigit()) / len(heads)
            if text_ratio < 0.8:
                continue
            data, k = [], ri + 1
            while k < len(rows):
                span = [str(rows[k][j]).strip() if j < len(rows[k]) else '' for j in range(s, e + 1)]
                if all(x == '' for x in span):
                    break
                data.append(span)
                consumed.add(k)
                k += 1
            if not data:
                continue
            blocks.append({'header_row': ri, 'start': s, 'end': e,
                           'headers': heads, 'data': data})
    return blocks
