#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""setup.py —— 生成 config.json（第一次用跑一次）

    python3 setup.py                     # 交互式，一路问到底
    python3 setup.py --check             # 只验证现有配置能不能通
    python3 setup.py --app-id cli_xx --app-secret xx \
                     --base "https://xxx.feishu.cn/base/XXXX?table=tblYYY"

只做三步：换 token → 列数据表 → 列字段，然后把配置写到技能目录下的 config.json。
"""
import argparse
import json
import os
import re
import sys

import bitable as B

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, '..', 'config.json')


def ask(prompt, default=None):
    tip = f'{prompt}' + (f'（回车用 {default}）' if default else '')
    v = input(tip + '：').strip()
    return v or (default or '')


def parse_base(s):
    s = (s or '').strip()
    m = re.search(r'/base/([A-Za-z0-9]+)', s)
    base = m.group(1) if m else s
    mt = re.search(r'[?&]table=(tbl[A-Za-z0-9]+)', s)
    return base, (mt.group(1) if mt else None)


def pick(items, label, id_key, name_key, preset=None):
    if preset:
        for it in items:
            if preset in (it.get(id_key), it.get(name_key)):
                return it
    print(f'\n可用{label}：')
    for i, it in enumerate(items, 1):
        print(f"  {i}. {it.get(name_key)}   ({it.get(id_key)})")
    while True:
        v = input(f'选择{label}序号：').strip()
        if v.isdigit() and 1 <= int(v) <= len(items):
            return items[int(v) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--app-id')
    ap.add_argument('--app-secret')
    ap.add_argument('--base', help='多维表格链接或 app_token')
    ap.add_argument('--table', help='表名或 table_id')
    ap.add_argument('--match', help='匹配字段，逗号分隔，如「稿件标题」')
    ap.add_argument('--never-write', default='复盘备注', help='永不写入的字段，逗号分隔')
    ap.add_argument('--check', action='store_true', help='只验证配置')
    a = ap.parse_args()

    if a.check:
        return check()

    if not os.path.exists(CFG) and not a.app_id:
        print('第一次使用，需要你的飞书自建应用凭证。')
        print('怎么拿：open.feishu.cn → 创建企业自建应用 → 凭证与基础信息\n')

    app_id = a.app_id or ask('App ID')
    app_secret = a.app_secret or ask('App Secret')
    base_in = a.base or ask('多维表格链接（浏览器地址栏整条粘贴）')
    base_token, table_from_url = parse_base(base_in)

    try:
        tok = B.get_token(app_id, app_secret, force=True)
        print('✓ 凭证可用，token 已拿到')
    except B.BitableError as e:
        print(f'✗ 凭证不对：[{e.code}] {e.msg}')
        print('  检查 App ID / App Secret 是否复制完整（Secret 只显示一次，忘了要重置）')
        return 1

    try:
        tables = B.list_tables(tok, base_token)
    except B.BitableError as e:
        print(f'✗ 看不到这个多维表格：[{e.code}] {e.msg}')
        print('  常见原因：')
        print('  1) 应用没有被加成表格协作者 → 在表格右上角「分享」里把应用加为「可编辑」')
        print('  2) 应用没开权限 → 开发者后台「权限管理」勾 bitable:app（读写多维表格）')
        return 1
    if not tables:
        print('✗ 这个多维表格里没有数据表')
        return 1
    print(f'✓ 拿到 {len(tables)} 张数据表')

    tb = pick(tables, '数据表', 'table_id', 'name', a.table or table_from_url)
    fields = B.list_fields(tok, base_token, tb['table_id'])
    print(f"\n表「{tb['name']}」有 {len(fields)} 个字段：")
    for f in fields:
        t = B.TYPE_NAME.get(f['type'], f['type'])
        flag = '  [只读]' if f['type'] in B.SKIP_TYPES else ''
        print(f"  {f['field_name']:<18}{t}{flag}")

    names = [f['field_name'] for f in fields]
    guess = [n for n in names if any(k in n for k in ('标题', '稿号', '编号', '名称', '姓名'))]
    if a.match:
        match_fields = [x.strip() for x in a.match.split(',') if x.strip()]
    else:
        print('\n「匹配字段」用来判断表格里的某一行对应表里的哪条记录，')
        print('相当于数据库的主键。建议选不会重复的：标题、稿号、编号、姓名。')
        d = ','.join(guess[:1]) if guess else (names[0] if names else '')
        match_fields = [x.strip() for x in ask('匹配字段', d).replace('，', ',').split(',') if x.strip()]

    for m in match_fields:
        if m not in names:
            print(f'✗ 表里没有字段「{m}」，可用的是：{"、".join(names)}')
            return 1

    never = [x.strip() for x in a.never_write.replace('，', ',').split(',') if x.strip()]
    cfg = {'app_id': app_id, 'app_secret': app_secret,
           'base_token': base_token, 'table_id': tb['table_id'], 'table_name': tb['name'],
           'match_fields': match_fields, 'never_write': never,
           'field_map': {}, 'create_missing': False}
    json.dump(cfg, open(CFG, 'w'), ensure_ascii=False, indent=1)
    os.chmod(CFG, 0o600)
    print(f'\n✓ 配置已写入 {os.path.relpath(CFG, os.path.join(HERE, ".."))}（权限 600）')
    print('  下一步：python3 fill.py 你的表格.xlsx      ← 先预览')
    return 0


def check():
    if not os.path.exists(CFG):
        print('没有 config.json，先跑 python3 setup.py')
        return 1
    cfg = json.load(open(CFG))
    try:
        tok = B.get_token(cfg['app_id'], cfg['app_secret'])
        print('✓ 1/3 凭证有效')
        tables = B.list_tables(tok, cfg['base_token'])
        ok = any(t['table_id'] == cfg['table_id'] for t in tables)
        print(f"✓ 2/3 能看到多维表格，共 {len(tables)} 张表" + ('' if ok else '（但配置里的 table_id 不在其中）'))
        fields = B.list_fields(tok, cfg['base_token'], cfg['table_id'])
        recs = B.list_records(tok, cfg['base_token'], cfg['table_id'])
        print(f"✓ 3/3 表「{cfg.get('table_name', '')}」{len(fields)} 字段 / {len(recs)} 条记录")
        miss = [m for m in cfg['match_fields'] if m not in [f['field_name'] for f in fields]]
        if miss:
            print(f'✗ 匹配字段不存在：{"、".join(miss)}')
            return 1
        print('\n全部就绪，可以跑：python3 fill.py 你的表格.xlsx')
        return 0
    except B.BitableError as e:
        hint = B.HINT.get(e.code)
        print(f'✗ [{e.code}] {e.msg}')
        if hint:
            print('  ' + hint)
        return 1


if __name__ == '__main__':
    sys.exit(main())
