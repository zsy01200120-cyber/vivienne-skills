#!/usr/bin/env python3
"""内容复盘 · 第 3 步：写回一个字段

只认三个分类字段：选题类型 / 标题结构 / 追热点。
已有值一律不覆盖（人工或上一轮模型填的都算数），返回 SKIP。

用法：
  python3 apply.py <record_id> 选题类型 方法论
  python3 apply.py <record_id> 标题结构 疑问型
  python3 apply.py <record_id> 追热点 true
"""
import sys
import lib


def main():
    if len(sys.argv) < 4:
        print('用法: apply.py <record_id> <字段> <取值>')
        return 2
    rid, field, value = sys.argv[1], sys.argv[2], sys.argv[3].strip()

    if field not in lib.CLASSIFY_FIELDS:
        print(f'拒绝：只允许写 {lib.CLASSIFY_FIELDS}，收到 {field}')
        return 2

    if field == lib.F_TOPIC and value not in lib.TOPIC_OPTIONS:
        print(f'拒绝：选题类型只接受 {lib.TOPIC_OPTIONS}')
        return 2
    if field == lib.F_HEADLINE and value not in lib.HEADLINE_OPTIONS:
        print(f'拒绝：标题结构只接受 {lib.HEADLINE_OPTIONS}')
        return 2

    tok = lib.token()
    recs = {r['record_id']: r for r in lib.fetch_all(tok, lib.TID_STATS)}
    rec = recs.get(rid)
    if not rec:
        print(f'SKIP 记录不存在: {rid}')
        return 1

    cur = lib.text_of(rec['fields'].get(field))
    if cur and cur not in ('false', 'False'):
        print(f'SKIP 已有值，不覆盖: {field} = {cur}')
        return 0

    if field == lib.F_HOT:
        payload = value.lower() in ('true', '1', 'yes', '是')
    else:
        payload = value

    lib.update(tok, lib.TID_STATS, rid, {field: payload})
    print(f'OK {rid} {field} = {payload}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
