#!/usr/bin/env python3
"""审稿意见 · 第 2 步：写回（兜底用，人工写过的绝不覆盖）

用法：python3 apply.py <record_id> <字段名> "<文本>" [--force]
字段名为 一审意见 / 二审意见 / 三审意见

规则：
  - 目标字段已有内容 -> 默认跳过，打印 SKIP，退出码 0
  - 加 --force 才强制覆盖（一般不要用）
"""
import sys
sys.path.insert(0, '/path/to/home/.workbuddy/skills/gzh-review-workflow')
import deploy_api as A

BASE = 'YOUR_VALUE'
TID = 'YOUR_RESOURCE_ID'
FIELDS = ('一审意见', '二审意见', '三审意见')


def text_of(v):
    if isinstance(v, list):
        return ''.join(x.get('text', '') for x in v if isinstance(x, dict)).strip()
    if isinstance(v, str):
        return v.strip()
    return ''


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    if len(args) < 3:
        print('用法: python3 apply.py <record_id> <字段名> "<文本>" [--force]')
        return 1
    rid, field, text = args[0], args[1], args[2]
    if field not in FIELDS:
        print('字段名只接受 ' + '/'.join(FIELDS))
        return 1

    aid, sec = A.load_cred()
    tok, _ = A.get_token(aid, sec)

    try:
        cur = A.http('GET', f'/open-apis/bitable/v1/apps/{BASE}/tables/{TID}/records/{rid}', tok)
        old = text_of(cur['record']['fields'].get(field))
    except A.ApiError as e:
        print(f'FAIL 读取记录失败 {e.code} {e.msg[:150]}')
        return 1

    if old and not force:
        print(f'SKIP {rid} {field} 已有内容，保留人工填写的：{old[:60]}')
        return 0

    try:
        A.http('PUT', f'/open-apis/bitable/v1/apps/{BASE}/tables/{TID}/records/{rid}',
               tok, {'fields': {field: text}})
        print(f'OK {rid} {field} = {text}')
    except A.ApiError as e:
        print(f'FAIL {e.code} {e.msg[:200]}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
