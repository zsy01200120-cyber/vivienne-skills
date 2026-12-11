"""公众号内容复盘 · 公共层

复用 gzh-review-workflow 的凭证与 HTTP 封装，避免两套凭证、两套鉴权。
"""
import os
import sys
import json

REVIEW_DIR = os.path.expanduser('~/.workbuddy/skills/gzh-review-workflow')
if REVIEW_DIR not in sys.path:
    sys.path.insert(0, REVIEW_DIR)

import deploy_api as A  # noqa: E402

BASE = 'YOUR_VALUE'
TID_REVIEW = 'YOUR_RESOURCE_ID'   # 稿件审核
TID_STATS = 'YOUR_VALUE'    # 内容复盘

# 复盘表字段名（与表内完全一致，改表时同步改这里）
F_TITLE = '稿件标题'
F_AUTHOR = '作者'
F_TOPIC = '选题类型'
F_DATE = '首发日期'
F_HEADLINE = '标题结构'
F_CHARS = '篇幅（字）'
F_VISUALS = '图表数'
F_HOT = '追热点'
F_DELIVER = '送达人数'
F_READ = '阅读量'
F_SHARE = '分享次数'
F_WOW = '在看'
F_COMMENT = '留言数'
F_NEWFAN = '新增关注'
F_LOSTFAN = '取消关注'
F_LIKE = '点赞'
F_NOTE = '复盘备注'
F_GW = '稿号'
F_REVIEWHRS = '审核用时（小时）'

TOPIC_OPTIONS = ['方法论', '个股分析', '行业拆解', '宏观解读', '热点解读']
HEADLINE_OPTIONS = ['数字型', '疑问型', '对比型', '结论前置', '悬念型']
CLASSIFY_FIELDS = [F_TOPIC, F_HEADLINE, F_HOT]
METRIC_FIELDS = [F_DELIVER, F_READ, F_SHARE, F_WOW, F_LIKE, F_COMMENT]


def token():
    aid, sec = A.load_cred()
    return A.get_token(aid, sec)[0]


def fetch_all(tok, tid, page_size=100):
    out, pt = [], None
    while True:
        p = f'/open-apis/bitable/v1/apps/{BASE}/tables/{tid}/records?page_size={page_size}'
        if pt:
            p += '&page_token=' + pt
        d = A.http('GET', p, tok)
        out += d.get('items', [])
        pt = d.get('page_token')
        if not d.get('has_more'):
            break
    return out


def update(tok, tid, rid, fields):
    path = f'/open-apis/bitable/v1/apps/{BASE}/tables/{tid}/records/{rid}'
    return A.http('PUT', path, tok, {'fields': fields})


def text_of(v):
    """把各种单元格值拍平成纯文本"""
    if v is None:
        return ''
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, dict):
        return (v.get('text') or v.get('link') or '').strip()
    if isinstance(v, list):
        s = ''.join(x.get('text', '') for x in v if isinstance(x, dict))
        if not s and v and isinstance(v[0], dict):
            s = v[0].get('name', '')
        return s.strip()
    return str(v).strip()


def doc_token_of(fields):
    v = fields.get('原文链接（飞书文档）')
    if isinstance(v, dict):
        v = v.get('link') or v.get('text')
    elif isinstance(v, list) and v:
        v = v[0].get('link') or v[0].get('text')
    if not isinstance(v, str):
        return None
    for seg in v.rstrip('/').split('/'):
        if len(seg) == 27 and seg[0].isalpha():
            return seg
    return v.rstrip('/').split('/')[-1] or None


def gw_to_doc(tok):
    """稿号 -> 飞书文档 token，靠审稿台账关联"""
    m = {}
    for r in fetch_all(tok, TID_REVIEW):
        f = r['fields']
        gw = text_of(f.get('稿号'))
        doc = doc_token_of(f)
        if gw and doc:
            m[gw] = doc
    return m


def raw_content(tok, doc):
    try:
        d = A.http_raw('GET', f'/open-apis/docx/v1/documents/{doc}/raw_content', tok)
        return (d.get('data') or {}).get('content') or ''
    except Exception:
        return None


def blocks(tok, doc):
    out, pt = [], None
    while True:
        p = f'/open-apis/docx/v1/documents/{doc}/blocks?page_size=500'
        if pt:
            p += '&page_token=' + pt
        d = A.http('GET', p, tok)
        out += d.get('items', [])
        pt = d.get('page_token')
        if not d.get('has_more'):
            break
    return out
