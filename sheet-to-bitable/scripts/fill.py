#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fill.py —— 把 Excel 里的数据回填到飞书多维表格

默认只预览不写。确认后加 --commit。

    python3 fill.py 数据.xlsx
    python3 fill.py 数据.xlsx --commit
    python3 fill.py 数据.xlsx --map "内容标题=稿件标题" --map "发文日期=首发日期"

行为边界（重要）：
  · 只写 config 里 field_map / 自动对应上的列，表格里没出现的字段一律不动
  · never_write 里的字段（默认含「复盘备注」）永不写入
  · 匹配不上的行默认跳过，不会新建；要新建加 --create
  · 写之前自动备份当前全部记录到 backups/
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

import bitable as B
import sheetread as R

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CFG = os.path.join(HERE, '..', 'config.json')

# 常见列名 → 规范名（规范名再和目标表字段名对齐）
ALIAS = {
    'read_user': '阅读人数', '阅读人数': '阅读人数', '阅读用户数': '阅读人数',
    'read_count': '阅读次数', '阅读次数': '阅读次数', '阅读量': '阅读次数',
    'like': '点赞', 'like_user': '点赞', '点赞': '点赞', '点赞数': '点赞',
    'zaikan': '在看', 'zaikan_user': '在看', '在看': '在看', '好看': '在看', '在看数': '在看',
    'share': '分享人数', 'share_user': '分享人数', '分享人数': '分享人数',
    '分享次数': '分享次数', '转发': '分享人数',
    'collect': '收藏', 'collection_user': '收藏', '收藏': '收藏',
    '微信收藏人数': '收藏', '收藏数': '收藏',
    'comment': '留言数', 'comment_count': '留言数', '留言': '留言数',
    '留言数': '留言数', '评论数': '留言数',
    'title': '稿件标题', '标题': '稿件标题', '内容标题': '稿件标题',
    '文章标题': '稿件标题', '稿件标题': '稿件标题',
    'date': '首发日期', '日期': '首发日期', '发表日期': '首发日期',
    '发文日期': '首发日期', '发布时间': '首发日期', '首发日期': '首发日期',
    '发文时间': '首发日期', '发表时间': '首发日期', '推送时间': '首发日期',
    'url': '链接', '内容链接': '链接', '链接': '链接', '原文链接': '链接',
    '文章链接': '链接', '地址': '链接',
    'channel': '渠道', '渠道': '渠道', '传播渠道': '渠道',
}

PUNCT = '，。！？、：；\u201c\u201d\u2018\u2019（）()[]【】|｜-—·:,.!?"\'~ \t\u3000'


def norm(s):
    s = str(s or '').strip().lower()
    s = s.translate({ord(c): None for c in PUNCT})
    s = re.sub(r'[（(][^）)]*[）)]', '', s)      # 去掉「（字）」「（小时）」这类单位
    return s


def load_cfg(path):
    if not os.path.exists(path):
        raise SystemExit(f'没有配置文件：{path}\n先跑：python3 setup.py')
    cfg = json.load(open(path, encoding='utf-8'))
    for k in ('app_id', 'app_secret', 'base_token', 'table_id'):
        if not cfg.get(k):
            raise SystemExit(f'config.json 缺 {k}，先跑 python3 setup.py')
    cfg.setdefault('never_write', ['复盘备注'])
    cfg.setdefault('match_fields', [])
    cfg.setdefault('field_map', {})
    cfg.setdefault('create_missing', False)
    return cfg


# ---------------- 列 → 字段 ----------------
def build_mapping(headers, fields, cfg):
    """返回 {列下标: 字段对象}，以及每列的判定依据"""
    by_name = {norm(f['field_name']): f for f in fields}
    explicit = {norm(k): v for k, v in (cfg.get('field_map') or {}).items()}
    out, notes = {}, []
    for j, h in enumerate(headers):
        h = str(h).strip()
        if not h:
            continue
        # 1) 配置里显式指定
        tgt = explicit.get(norm(h))
        if tgt and norm(tgt) in by_name:
            out[j] = by_name[norm(tgt)]
            notes.append((h, tgt, '配置指定'))
            continue
        # 2) 列名本身就是字段名
        if norm(h) in by_name:
            out[j] = by_name[norm(h)]
            notes.append((h, out[j]['field_name'], '同名'))
            continue
        # 3) 同义词 → 规范名 → 字段名
        canon = ALIAS.get(norm(h)) or ALIAS.get(h.strip().lower())
        if canon and norm(canon) in by_name:
            out[j] = by_name[norm(canon)]
            notes.append((h, canon, '同义词'))
            continue
        notes.append((h, None, '未对应'))
    return out, notes


def pick_block(blocks, fields, cfg):
    """选「最像目标表」的块：能对上的字段最多，且含匹配字段"""
    need = {norm(x) for x in cfg['match_fields']}
    best, best_score = None, -1
    for b in blocks:
        mp, _ = build_mapping(b['headers'], fields, cfg)
        hit = len(mp)
        names = {norm(f['field_name']) for f in mp.values()}
        if need and not (need & names):
            continue
        if hit > best_score:
            best, best_score = b, hit
    if best is None and blocks:
        # 没有匹配字段时退化为最大的块（后面会报错提示）
        best = max(blocks, key=lambda b: len(b['headers']))
    return best


def record_key(fields_vals, cfg):
    for name in cfg['match_fields']:
        v = fields_vals.get(name)
        if v not in (None, '', []):
            return norm(v if not isinstance(v, list) else v[0])
    return None


def same_day(a, b):
    try:
        da = dt.date.fromtimestamp(a / 1000)
        db = dt.date.fromtimestamp(b / 1000)
        return da == db
    except Exception:
        return False


def same(a, b):
    if isinstance(a, dict) or isinstance(b, dict):
        ga = a.get('link') if isinstance(a, dict) else a
        gb = b.get('link') if isinstance(b, dict) else b
        return str(ga).strip() == str(gb).strip()
    if isinstance(a, list) or isinstance(b, list):
        la = a if isinstance(a, list) else ([a] if a not in (None, '') else [])
        lb = b if isinstance(b, list) else ([b] if b not in (None, '') else [])
        return [str(x).strip() for x in la] == [str(x).strip() for x in lb]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 1e-6
    return str(a if a is not None else '').strip() == str(b if b is not None else '').strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file', nargs='?', help='Excel/CSV 文件')
    ap.add_argument('--config', default=DEFAULT_CFG)
    ap.add_argument('--sheet', default=None, help='工作表名，默认第一张')
    ap.add_argument('--map', action='append', default=[], metavar='列名=字段名',
                    help='临时指定列对应关系，可重复')
    ap.add_argument('--create', action='store_true', help='表里没有的行也新建记录')
    ap.add_argument('--commit', action='store_true', help='真写；不加只预览')
    ap.add_argument('--show-fields', action='store_true', help='只列出目标表字段后退出')
    ap.add_argument('--set', action='append', default=[], metavar='字段=值',
                    help='给这批数据统一写一个固定值，可重复')
    a = ap.parse_args()

    cfg = load_cfg(a.config)
    tok = B.get_token(cfg['app_id'], cfg['app_secret'])

    fields = B.list_fields(tok, cfg['base_token'], cfg['table_id'])
    if a.show_fields:
        print(f"目标表 {cfg.get('table_name', cfg['table_id'])} 共 {len(fields)} 个字段：")
        for f in fields:
            t = B.TYPE_NAME.get(f['type'], f['type'])
            ro = '  [只读，跳过]' if f['type'] in B.SKIP_TYPES else ''
            print(f"  {f['field_name']:<16}{t}{ro}")
        return 0

    if not a.file:
        raise SystemExit('用法：python3 fill.py 数据.xlsx [--commit]')
    for m in a.map:
        if '=' not in m:
            raise SystemExit(f'--map 格式应为 列名=字段名，收到：{m}')
        k, v = m.split('=', 1)
        cfg['field_map'][k.strip()] = v.strip()

    consts = dict(cfg.get('const_fields') or {})
    for kv in a.set:
        if '=' not in kv:
            raise SystemExit(f'--set 格式应为 字段=值，收到：{kv}')
        k, v = kv.split('=', 1)
        consts[k.strip()] = v.strip()

    rows, sheets, used = R.read_grid(a.file, a.sheet)
    print(f'读入 {os.path.basename(a.file)}｜工作表「{used}」｜{len(rows)} 行')
    if len(sheets) > 1:
        print(f'  该文件有 {len(sheets)} 张工作表：{"、".join(sheets)}（用了「{used}」，可加 --sheet 指定）')

    blocks = R.split_blocks(rows)
    if not blocks:
        raise SystemExit('这张表里没找到「表头 + 数据」的结构，把前 5 行发我看看')
    blk = pick_block(blocks, fields, cfg)
    mp, notes = build_mapping(blk['headers'], fields, cfg)

    print(f"\n选中表头：第 {blk['header_row'] + 1} 行，{len(blk['headers'])} 列 / {len(blk['data'])} 行数据")
    print('列对应关系：')
    for h, tgt, how in notes:
        if tgt:
            f = [x for x in fields if x['field_name'] == tgt][0]
            warn = '（只读，忽略）' if f['type'] in B.SKIP_TYPES else ''
            print(f"  {h:<18} → {tgt:<14}{how}{warn}")
        else:
            print(f"  {h:<18} → （不写入）  表里没有对应字段")
    if not mp:
        raise SystemExit('\n一列都没对上。用 --map "表格列名=飞书字段名" 手工指定，或先 --show-fields 看字段名')

    # ---- 组装待写数据 ----
    ftype_of = {f['field_name']: f for f in fields}
    built, skipped_vals = [], 0
    for i, raw in enumerate(blk['data']):
        vals, touched = {}, False
        for j, f in mp.items():
            if f['field_name'] in cfg['never_write']:
                continue
            v = raw[j] if j < len(raw) else ''
            cv = B.to_field_value(v, f['type'], f.get('property'))
            if cv is B.SKIP:
                skipped_vals += 1
                continue
            if cv is None:
                continue
            vals[f['field_name']] = cv
            touched = True
        if touched:
            built.append({'idx': i + 2, 'raw': raw, 'fields': vals})

    # 整批共享的固定值（如「数据来源」「统计区间」）
    const_payload = {}
    for fn, raw in consts.items():
        f = ftype_of.get(fn)
        if not f:
            print(f'  ! 常量字段「{fn}」在目标表里不存在，已忽略')
            continue
        cv = B.to_field_value(raw, f['type'], f.get('property'))
        if cv is not B.SKIP and cv is not None:
            const_payload[fn] = cv
    if const_payload:
        for b in built:
            b['fields'].update(const_payload)
        print(f"  · 统一写入：{'、'.join(const_payload.keys())}")

    # 同一篇可能因为「渠道」被拆成多行（公众号导出常见）：
    # 有关键字 全部/合计/总计 的维度列时，只保留那一行；否则报错让人处理
    groups = {}
    for b in built:
        groups.setdefault(record_key(b['fields'], cfg), []).append(b)
    dups = {k: v for k, v in groups.items() if k and len(v) > 1}
    if dups:
        dim_j = token = None
        for j, h in enumerate(blk['headers']):
            if re.search(r'渠道|来源|channel|来源类型', str(h)):
                col = [str(r[j]).strip() for r in blk['data'] if j < len(r)]
                for t in ('全部', '合计', '总计', '汇总', '全网'):
                    if t in col:
                        dim_j, token = j, t
                        break
                if dim_j is not None:
                    break
        if dim_j is not None:
            keep = [b for b in built
                    if dim_j < len(b['raw']) and str(b['raw'][dim_j]).strip() == token]
            print(f"\n检测到 {len(dups)} 篇被「{blk['headers'][dim_j]}」拆成多行，"
                  f"只取「{token}」那一行（{len(built)} → {len(keep)} 行）")
            built = keep
        else:
            k0 = list(dups)[0]
            print(f'\n✗ {len(dups)} 组记录重复，且没有可用的「全部/合计」列。例如：'
                  f'{dups[k0][0]["fields"].get(cfg["match_fields"][0])}')
            print('  两种处理：1) 在表格里只保留汇总行；2) 给表加一列区分后重跑')
            return 1

    rows_out = built

    if not rows_out:
        raise SystemExit('没有可写入的数据行（值都为空或类型都对不上）')

    # ---- 比对已有记录 ----
    recs = B.list_records(tok, cfg['base_token'], cfg['table_id'])
    index = {}
    for r in recs:
        k = record_key(r.get('fields', {}), cfg)
        if k:
            index[k] = r
    print(f'\n目标表现有 {len(recs)} 条记录，可用于匹配的键 {len(index)} 个')

    ftypes = {f['field_name']: f['type'] for f in fields}

    def same_val(fn, a, b):
        if ftypes.get(fn) == B.T_DATE and isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return same_day(a, b)          # 日期只比到天，不因为时分秒不同就覆盖
        return same(a, b)

    plan = []
    for row in rows_out:
        k = record_key(row['fields'], cfg)
        old = index.get(k) if k else None
        if old:
            diff = {fn: v for fn, v in row['fields'].items()
                    if not same_val(fn, old.get('fields', {}).get(fn), v)}
            plan.append(('更新', row, old, diff))
        else:
            plan.append(('新建', row, None, row['fields']))

    upd = [p for p in plan if p[0] == '更新' and p[3]]
    new = [p for p in plan if p[0] == '新建']
    noop = [p for p in plan if p[0] == '更新' and not p[3]]

    print(f'\n计划：更新 {len(upd)} 条、无变化 {len(noop)} 条、新建 {len(new)} 条'
          + ('' if a.create or cfg.get('create_missing') else '（新建已禁用，将跳过）'))
    key_name = cfg['match_fields'][0] if cfg['match_fields'] else '（无匹配字段）'
    for act, row, old, diff in plan[:40]:
        label = str(row['fields'].get(key_name, '?'))[:30]
        if act == '更新':
            print(f"  {act} {label:<32}{'、'.join(diff.keys()) if diff else '无变化'}")
        else:
            print(f"  {act} {label:<32}{'、'.join(row['fields'].keys())}")
    if len(plan) > 40:
        print(f'  …… 还有 {len(plan) - 40} 条')
    if skipped_vals:
        print(f'\n注意：有 {skipped_vals} 个值类型对不上（如数字列填了文字），已跳过')

    if not a.commit:
        print('\n预览模式，未写表。确认后加 --commit')
        return 0

    # ---- 备份 ----
    bdir = os.path.join(HERE, '..', 'backups')
    os.makedirs(bdir, exist_ok=True)
    stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    bpath = os.path.join(bdir, f"{cfg['table_id']}-{stamp}.json")
    json.dump({'table': cfg['table_id'], 'at': stamp, 'records': recs},
              open(bpath, 'w'), ensure_ascii=False, indent=1)
    print(f'\n已备份现有记录 → {os.path.relpath(bpath, os.path.join(HERE, ".."))}')

    n_upd = n_new = 0
    for act, row, old, diff in plan:
        if act == '更新' and diff:
            B.update_record(tok, cfg['base_token'], cfg['table_id'], old['record_id'], diff)
            n_upd += 1
        elif act == '新建' and (a.create or cfg.get('create_missing')):
            B.create_records(tok, cfg['base_token'], cfg['table_id'], [row['fields']])
            n_new += 1
    print(f'完成：更新 {n_upd} 条，新建 {n_new} 条')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except B.BitableError as e:
        hint = B.HINT.get(e.code)
        print(f'\n飞书返回错误 [{e.code}] {e.msg}')
        if hint:
            print('可能原因：' + hint)
        sys.exit(1)
