#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bitable.py —— 飞书多维表格最小客户端（零第三方依赖）

只做表格读写需要的那几个接口：
  换 tenant_access_token（带磁盘缓存）、列数据表、列字段、分页读记录、建/改记录。

字段类型的值转换在 to_field_value() 里，这是最容易翻车的地方：
数字列塞字符串、日期列塞 "2026-12-01"、单选列塞不存在的选项，飞书都不会报错，
而是静默丢弃或写进去之后显示异常。所以这里按 type 严格转换，转不了就返回 SKIP。
"""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request

BASE = "https://open.feishu.cn"
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", ".token_cache.json")

# 字段类型编号（飞书文档）
T_TEXT, T_NUMBER, T_SELECT, T_MULTI = 1, 2, 3, 4
T_DATE, T_CHECK, T_PERSON = 5, 7, 11
T_PHONE, T_URL, T_ATTACH = 13, 15, 17
T_FORMULA, T_AUTONO, T_CREATED, T_MODIFIED = 20, 1005, 1001, 1002

READONLY = {T_FORMULA, T_AUTONO, T_CREATED, T_MODIFIED, 1003, 1004}
SKIP_TYPES = READONLY | {T_ATTACH, T_PERSON, 22, 23, 18, 21}

TYPE_NAME = {1: '文本', 2: '数字', 3: '单选', 4: '多选', 5: '日期', 7: '复选框',
             11: '人员', 13: '电话', 15: '链接', 17: '附件', 20: '公式',
             1001: '创建时间', 1002: '修改时间', 1005: '自动编号'}


class BitableError(RuntimeError):
    def __init__(self, code, msg, path=''):
        super().__init__(f'[{code}] {msg}')
        self.code, self.msg, self.path = code, msg, path


HINT = {
    99991663: '应用凭证错误：检查 config.json 里的 app_id / app_secret',
    99991661: 'tenant_access_token 无效或过期，删掉 .token_cache.json 重试',
    1254001: '请求体不合法：多半是字段类型对不上（数字列传了文字、日期格式不对）',
    1254004: '字段不存在：检查 config.json 的 field_map 里写的字段名，要和表里一模一样',
    1254045: '记录不存在：目标记录可能已被删除',
    91403: '应用没有这张表的权限：把应用加成该多维表格的协作者（可编辑）',
    91402: 'NOTEXIST：base_token 或 table_id 不对，或应用看不到这张表',
    1254302: '权限不足：应用需要 bitable:app 读写权限，并成为表格协作者',
}


def _post(path, body, token=None, method='POST'):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header('Content-Type', 'application/json; charset=utf-8')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        raw = e.read().decode('utf-8', 'replace')
        try:
            j = json.loads(raw)
        except Exception:
            raise BitableError(e.code, raw[:200], path)
        raise BitableError(j.get('code'), j.get('msg', ''), path)


def call(method, path, token=None, body=None):
    if method == 'GET':
        req = urllib.request.Request(BASE + path)
        if token:
            req.add_header('Authorization', 'Bearer ' + token)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            raw = e.read().decode('utf-8', 'replace')
            try:
                j = json.loads(raw)
            except Exception:
                raise BitableError(e.code, raw[:200], path)
            raise BitableError(j.get('code'), j.get('msg', ''), path)
    else:
        j = _post(path, body, token, method)
    if j.get('code') not in (0, None):
        raise BitableError(j.get('code'), j.get('msg', ''), path)
    return j.get('data', j)


# ---------------- 凭证 ----------------
def get_token(app_id, app_secret, force=False):
    """tenant_access_token，2 小时有效，缓存到磁盘并提前 10 分钟续"""
    key = app_id
    if not force and os.path.exists(CACHE):
        try:
            c = json.load(open(CACHE))
            if c.get('app_id') == key and c.get('expire', 0) > time.time() + 600:
                return c['token']
        except Exception:
            pass
    j = _post('/open-apis/auth/v3/tenant_access_token/internal',
              {'app_id': app_id, 'app_secret': app_secret})
    if j.get('code') != 0:
        raise BitableError(j.get('code'), j.get('msg', ''), 'auth')
    tok = j['tenant_access_token']
    try:
        json.dump({'app_id': key, 'token': tok,
                   'expire': time.time() + int(j.get('expire', 7200))},
                  open(CACHE, 'w'))
    except Exception:
        pass
    return tok


# ---------------- 元数据 ----------------
def list_tables(tok, app_token):
    d = call('GET', f'/open-apis/bitable/v1/apps/{app_token}/tables?page_size=100', tok)
    return d.get('items', [])


def list_fields(tok, app_token, table_id):
    out, pt = [], None
    while True:
        p = f'/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields?page_size=100'
        if pt:
            p += '&page_token=' + pt
        d = call('GET', p, tok)
        out += d.get('items', [])
        if not d.get('has_more'):
            return out
        pt = d.get('page_token')


def list_records(tok, app_token, table_id, view_id=None):
    out, pt = [], None
    while True:
        p = f'/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records?page_size=100'
        if view_id:
            p += '&view_id=' + view_id
        if pt:
            p += '&page_token=' + pt
        d = call('GET', p, tok)
        out += d.get('items', [])
        if not d.get('has_more'):
            return out
        pt = d.get('page_token')


def create_records(tok, app_token, table_id, records):
    """records: [{field: value}]，飞书单次上限 500，这里按 100 批"""
    ids = []
    for i in range(0, len(records), 100):
        chunk = [{'fields': r} for r in records[i:i + 100]]
        d = call('POST', f'/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create',
                 tok, {'records': chunk})
        ids += [r['record_id'] for r in d.get('records', [])]
    return ids


def update_record(tok, app_token, table_id, record_id, fields):
    return call('PUT', f'/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/{record_id}',
                tok, {'fields': fields})


# ---------------- 值转换 ----------------
class _Skip:
    def __repr__(self):
        return 'SKIP'


SKIP = _Skip()


def _num(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace(',', '').replace('，', '').replace(' ', '')
    s = s.replace('%', '').replace('¥', '').replace('￥', '')
    mult = 1
    if s.endswith('万'):
        mult, s = 10000, s[:-1]
    elif s.endswith('亿'):
        mult, s = 1e8, s[:-1]
    if s.endswith('+'):
        s = s[:-1]
    try:
        x = float(s)
    except ValueError:
        return 'NaN'
    x *= mult
    return int(x) if x == int(x) else x


def _date(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)) and 1e11 < v < 1e13:      # 已经是毫秒
        return int(v)
    if isinstance(v, float) and 20000 < v < 80000:            # Excel 序列号
        return int((dt.datetime(1899, 12, 30) + dt.timedelta(days=v)).timestamp() * 1000)
    s = str(v).strip()
    m = dt.datetime.fromisoformat(s) if 'T' in s else None
    if m:
        return int(m.timestamp() * 1000)
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d', '%Y/%m/%d',
                '%Y年%m月%d日', '%Y%m%d', '%m/%d/%Y'):
        try:
            return int(dt.datetime.strptime(s, fmt).timestamp() * 1000)
        except ValueError:
            continue
    digits = '' .join(ch for ch in s if ch.isdigit())
    if len(digits) == 8:
        try:
            return int(dt.datetime(int(digits[:4]), int(digits[4:6]), int(digits[6:])).timestamp() * 1000)
        except ValueError:
            return None
    return None


def to_field_value(v, ftype, options=None):
    """把单元格原值转成飞书该字段类型能吃的值；转不了返回 SKIP"""
    if v is None or (isinstance(v, str) and v.strip() == ''):
        return None
    if ftype in SKIP_TYPES:
        return SKIP

    if ftype == T_NUMBER:
        x = _num(v)
        if x == 'NaN':
            return SKIP
        return x

    if ftype == T_DATE:
        return _date(v)

    if ftype == T_CHECK:
        s = str(v).strip().lower()
        if s in ('1', 'true', 'y', 'yes', '是', '√', '✓', '对'):
            return True
        if s in ('0', 'false', 'n', 'no', '否', '×', 'x', ''):
            return False
        return SKIP

    if ftype == T_SELECT:
        return str(v).strip()

    if ftype == T_MULTI:
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()]
        s = str(v).strip()
        for sep in ('、', ',', '，', '/', '|'):
            if sep in s:
                return [x.strip() for x in s.split(sep) if x.strip()]
        return [s]

    if ftype == T_URL:
        s = str(v).strip()
        return {'link': s, 'text': s} if s.startswith('http') else SKIP

    if ftype == T_PHONE:
        return str(v).strip()

    return str(v).strip()
