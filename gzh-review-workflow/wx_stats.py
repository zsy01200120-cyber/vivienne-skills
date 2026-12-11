#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公众号官方数据接口 → 回填飞书审稿台账（方案 2：全自动）

接口：POST /datacube/getarticletotaldetail（获取发表内容发表详细数据）
官方文档：developers.weixin.qq.com/doc/subscription/api/wedata/news/api_getarticletotaldetail.html

一次性拿到（detail_list 里每篇的累计值）：
    read_user             阅读人数          ← 注意：是人数，不是后台显示的阅读次数
    read_user_source[]    阅读来源拆分      ← scene_desc 直接是中文字段名
    share_user            分享人数
    zaikan_user           在看
    like_user             点赞
    comment_count         留言数
    collection_user       收藏
    praise_money          赞赏金额（分）
    read_subscribe_user   阅读后关注人数
    read_delivery_rate    送达阅读率
    read_finish_rate      阅读完成率
    read_avg_activetime   平均阅读时长（分钟）
    read_jump_position[]  跳出位置分布

三个必须记住的口径：
1. read_user 是「人数」，公众号文章底部显示的是「次数」，两者本来就不相等。
2. 每篇只统计发表后 30 天，累计值到第 31 天封顶，之后不再增长。
3. detail_list 里每个 stat_date 都是「发表日 → 该日」的累加，所以要取最大的 stat_date。

用法：
    python3 wx_stats.py --check                     # 只验凭证和权限，不拉数据
    python3 wx_stats.py                             # 拉最近 45 天，预览匹配，不写
    python3 wx_stats.py --commit                    # 真写台账
    python3 wx_stats.py --commit --days 30
    python3 wx_stats.py --out ./wxdata              # 额外导出 articles.csv / daily.csv
    python3 wx_stats.py --read-count                # 用旧接口补「阅读次数」（可能随时下线）
    python3 wx_stats.py --fixture a.json            # 离线跑，用本地抓包 JSON 验证解析

凭证三种给法，优先级从高到低：
    --appid / --secret
    环境变量 WX_APPID / WX_SECRET
    同目录 credentials.json：{"appid": "wx...", "secret": "..."}

零第三方依赖，只用标准库。
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = 'https://api.weixin.qq.com'
HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN_CACHE = os.path.expanduser('~/.workbuddy/state/wx_token.json')

# 台账坐标（与 import_stats.py 保持一致）
BASE = 'YOUR_VALUE'
TID = 'YOUR_RESOURCE_ID'
COLLECT_FIELD = '数据采集时间'

# 接口字段 → 台账字段
METRIC_MAP = [
    ('阅读人数', 'read_user'),
    ('点赞', 'like_user'),
    ('在看', 'zaikan_user'),
    ('分享', 'share_user'),
    ('收藏', 'collection_user'),
]

SCENES = ['公众号消息', '聊天会话', '朋友圈', '公众号主页', '其他', '推荐', '搜一搜']

ERR_HINT = {
    40013: 'AppID 不对。确认填的是公众号的 AppID（wx 开头 18 位），不是小程序的、也不是第三方平台的',
    40125: 'AppSecret 不对，去开发者平台重新看一次（只显示一次，看不清就重置）',
    40164: '调用方 IP 不在白名单。去 开发者平台 → 开发密钥 → API IP 白名单 加上本机公网 IPv4',
    61004: '取 token 的 IP 未授权，和 40164 是同一份白名单',
    40243: 'AppSecret 被冻结，去开发者平台解冻，等 10 分钟再生效',
    48001: '接口无权限：账号未完成微信认证。认证号（含订阅号）才有数据统计权限',
    40001: 'access_token 无效，删掉 ~/.workbuddy/state/wx_token.json 重试',
    42001: 'access_token 过期，缓存续期出了问题',
    45009: '调用超限，换 token 太频繁了',
    45015: '查询区间不合法：end_date 最晚只能是昨天',
}


class WxError(RuntimeError):
    def __init__(self, code, msg):
        self.code, self.msg = code, msg
        super().__init__(f'[{code}] {msg}')


# ---------------- HTTP ----------------

def _post(path, payload=None, tok=None, tries=3):
    url = API + path + (f'?access_token={tok}' if tok else '')
    data = json.dumps(payload or {}, ensure_ascii=False).encode()
    last = None
    for i in range(tries):
        req = urllib.request.Request(
            url, data=data, method='POST',
            headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = json.loads(r.read().decode() or '{}')
            break
        except urllib.error.HTTPError as e:
            last = WxError(-1, f'HTTP {e.code} {e.read().decode()[:300]}')
            time.sleep(1 + i * 2)
        except (urllib.error.URLError, TimeoutError) as e:
            last = WxError(-1, f'网络错误 {e}')
            time.sleep(1 + i * 2)
    else:
        raise last

    code = body.get('errcode') or 0
    if code:
        hint = ERR_HINT.get(code, '')
        raise WxError(code, (body.get('errmsg') or '') + (f'  → {hint}' if hint else ''))
    return body


# ---------------- 凭证与 token ----------------

def load_cred(cli_appid=None, cli_secret=None):
    appid = cli_appid or os.environ.get('WX_APPID')
    secret = cli_secret or os.environ.get('WX_SECRET')
    if appid and secret:
        return appid, secret
    p = os.path.join(HERE, 'credentials.json')
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        return d.get('appid') or appid, d.get('secret') or secret
    return appid, secret


def _read_cache():
    if not os.path.exists(TOKEN_CACHE):
        return None
    try:
        return json.load(open(TOKEN_CACHE, encoding='utf-8'))
    except Exception:
        return None


def get_token(appid, secret, force=False):
    if not force:
        c = _read_cache()
        if c and c.get('appid') == appid and c.get('expire_at', 0) > time.time() + 600:
            return c['access_token'], 'cache'
    b = _post('/cgi-bin/stable_token', {
        'grant_type': 'client_credential',
        'appid': appid, 'secret': secret,
        'force_refresh': bool(force),
    })
    tok = b['access_token']
    os.makedirs(os.path.dirname(TOKEN_CACHE), exist_ok=True)
    json.dump({'appid': appid, 'access_token': tok,
               'expire_at': time.time() + int(b.get('expires_in', 7200))},
              open(TOKEN_CACHE, 'w', encoding='utf-8'))
    return tok, 'new'


# ---------------- 拉数据 ----------------

def fetch_articles(tok, begin, end, span=30):
    """按发文日期分片拉取。区间内『发表』的内容才会返回。"""
    out, cur, seg = [], begin, 0
    while cur <= end:
        seg_end = min(cur + dt.timedelta(days=span - 1), end)
        b = _post('/datacube/getarticletotaldetail',
                  {'begin_date': cur.isoformat(), 'end_date': seg_end.isoformat()}, tok)
        chunk = b.get('list') or []
        out += chunk
        seg += 1
        print(f'  拉取 {cur} ~ {seg_end}：{len(chunk)} 篇'
              + ('（微信侧数据有延迟）' if b.get('is_delay') else ''))
        cur = seg_end + dt.timedelta(days=1)
        if cur <= end:
            time.sleep(0.5)
    return out


def fetch_read_counts(tok, articles):
    """旧接口 getarticletotal 才有『阅读次数』。最大跨度 1 天，要按发文日逐日拉。"""
    out = {}
    for d in sorted({a.get('ref_date') for a in articles if a.get('ref_date')}):
        try:
            b = _post('/datacube/getarticletotal',
                      {'begin_date': d, 'end_date': d}, tok)
        except WxError as e:
            print(f'  ⚠️ {d} 取阅读次数失败：{e}')
            continue
        for it in b.get('list') or []:
            ds = it.get('details') or []
            if not ds:
                continue
            last = max(ds, key=lambda x: x.get('stat_date') or '')
            out[it.get('msgid')] = last.get('int_page_read_count')
        time.sleep(0.3)
    return out


def latest(art):
    ds = art.get('detail_list') or []
    if not ds:
        return {}
    return max(ds, key=lambda d: d.get('stat_date') or '')


def scene_map(detail):
    return {s.get('scene_desc'): s.get('user_count')
            for s in (detail.get('read_user_source') or [])}


def flatten(arts, read_counts=None):
    """接口原始结构 → 一行一篇的扁平记录"""
    rows = []
    for a in arts:
        d = latest(a)
        if not d:
            continue
        sc = scene_map(d)
        row = {
            'msgid': a.get('msgid'),
            'title': a.get('title') or '',
            'ref_date': a.get('ref_date') or '',
            'link': a.get('content_url') or '',
            'stat_date': d.get('stat_date') or '',
            '阅读人数': d.get('read_user'),
            '点赞': d.get('like_user'),
            '在看': d.get('zaikan_user'),
            '分享': d.get('share_user'),
            '收藏': d.get('collection_user'),
            '留言数': d.get('comment_count'),
            '阅读后关注': d.get('read_subscribe_user'),
            '阅读完成率': d.get('read_finish_rate'),
            '平均阅读时长': d.get('read_avg_activetime'),
            '送达阅读率': d.get('read_delivery_rate'),
        }
        for s in SCENES:
            row['来源_' + s] = sc.get(s)
        if read_counts and a.get('msgid') in read_counts:
            row['阅读次数'] = read_counts[a['msgid']]
        rows.append(row)
    return rows


def flatten_daily(arts):
    """每个统计日一行，用来画增长曲线"""
    out = []
    for a in arts:
        for d in a.get('detail_list') or []:
            out.append({
                '日期': d.get('stat_date'),
                'msgid': a.get('msgid'),
                '标题': a.get('title') or '',
                '阅读人数': d.get('read_user'),
                '点赞': d.get('like_user'),
                '在看': d.get('zaikan_user'),
                '分享': d.get('share_user'),
                '收藏': d.get('collection_user'),
                '留言数': d.get('comment_count'),
                '阅读完成率': d.get('read_finish_rate'),
                '平均阅读时长': d.get('read_avg_activetime'),
            })
    out.sort(key=lambda r: (r['日期'] or '', r['msgid'] or ''))
    return out


# ---------------- 与台账匹配 ----------------

PUNCT = '，。！？、：；\u201c\u201d\u2018\u2019（）()[]【】|｜-—·:,.!?"\'~'


def norm(s):
    s = str(s or '').strip()
    s = re.sub(r'[\s\u200b]+', '', s)
    s = s.translate({ord(ch): None for ch in PUNCT})
    return s.lower()


def text_of(v):
    if isinstance(v, list):
        return ''.join(x.get('text', '') for x in v if isinstance(x, dict)).strip()
    return str(v or '').strip()


def match_rows(rows, recs):
    """三级匹配：msgid > 标题全等(+日期) > 标题包含(+日期)"""
    by_msg, by_title = {}, []
    for it in recs:
        f = it['fields']
        title = text_of(f.get('稿件标题'))
        pub = f.get('实际发布时间')
        pubd = dt.date.fromtimestamp(pub / 1000) if pub else None
        if f.get('msgid'):
            by_msg[str(f['msgid']).strip()] = it
        by_title.append({'rec': it, 'n': norm(title), 'd': pubd, 'title': title})

    hits, misses = [], []
    for r in rows:
        n = norm(r['title'])
        try:
            rd = dt.date.fromisoformat(r['ref_date'])
        except Exception:
            rd = None
        hit, how = None, ''

        if r['msgid'] in by_msg:
            hit, how = by_msg[r['msgid']], 'msgid'
        if not hit:
            for c in by_title:
                if c['n'] and c['n'] == n and (not rd or not c['d'] or abs((c['d'] - rd).days) <= 1):
                    hit, how = c['rec'], '标题全等'
                    break
        if not hit:
            for c in by_title:
                if c['n'] and n and min(len(c['n']), len(n)) >= 6 and (c['n'] in n or n in c['n']):
                    if not rd or not c['d'] or abs((c['d'] - rd).days) <= 3:
                        hit, how = c['rec'], '标题包含'
                        break
        if hit:
            hits.append({'row': r, 'rec': hit, 'how': how})
        else:
            misses.append(r)
    return hits, misses


def fetch_records(tok):
    import deploy_api as A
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


# ---------------- 输出 ----------------

def write_csvs(rows, dailies, outdir):
    os.makedirs(outdir, exist_ok=True)
    a = os.path.join(outdir, 'articles.csv')
    d = os.path.join(outdir, 'daily.csv')
    with open(a, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ['空'])
        w.writeheader()
        w.writerows(rows)
    with open(d, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(dailies[0].keys()) if dailies else ['空'])
        w.writeheader()
        w.writerows(dailies)
    print(f'\n已导出 {a}（{len(rows)} 行）、{d}（{len(dailies)} 行）')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--appid'), ap.add_argument('--secret')
    ap.add_argument('--days', type=int, default=45, help='往前拉几天，默认 45')
    ap.add_argument('--begin'), ap.add_argument('--end')
    ap.add_argument('--commit', action='store_true', help='真写台账；不加只预览')
    ap.add_argument('--out', help='额外导出 articles.csv / daily.csv 到这目录')
    ap.add_argument('--read-count', action='store_true', help='额外用旧接口补「阅读次数」')
    ap.add_argument('--check', action='store_true', help='只验凭证/权限/白名单')
    ap.add_argument('--no-feishu', action='store_true',
                    help='只取数、不碰台账（服务器上还没配飞书凭证时用，配合 --out）')
    ap.add_argument('--fixture', help='离线模式：读本地 JSON（调试解析用，不联网）')
    a = ap.parse_args()

    today = dt.date.today()
    end = dt.date.fromisoformat(a.end) if a.end else today - dt.timedelta(days=1)
    begin = dt.date.fromisoformat(a.begin) if a.begin else end - dt.timedelta(days=a.days)

    # ---- 离线模式 ----
    if a.fixture:
        raw = json.load(open(a.fixture, encoding='utf-8'))
        arts = raw.get('list', raw) if isinstance(raw, dict) else raw
        print(f'[离线] 读到 {len(arts)} 篇')
        rows = flatten(arts)
        dailies = flatten_daily(arts)
    else:
        appid, secret = load_cred(a.appid, a.secret)
        if not (appid and secret):
            raise SystemExit(
                '缺 AppID / AppSecret。三种给法：\n'
                '  1) python3 wx_stats.py --appid wx... --secret ...\n'
                '  2) export WX_APPID=... WX_SECRET=...\n'
                f'  3) 写 {os.path.join(HERE, "credentials.json")}：{{"appid":"...","secret":"..."}}')
        tok, how = get_token(appid, secret)
        print(f'access_token 就绪（{how}）')

        if a.check:
            b0 = end - dt.timedelta(days=29)
            try:
                b = _post('/datacube/getarticletotaldetail',
                          {'begin_date': b0.isoformat(), 'end_date': end.isoformat()}, tok)
            except WxError as e:
                if e.code == 48001:
                    raise SystemExit(f'✗ 凭证有效，但账号没开数据统计权限：{e}\n'
                                     '  说明这是未认证的号。认证后重试（审核 1-5 个工作日）')
                raise
            arts0 = b.get('list') or []
            print('✓ 第一步：AppID + AppSecret 正确，token 拿到了')
            print('✓ 第二步：IP 白名单通过（不在白名单会在取 token 时就报 40164）')
            print('✓ 第三步：账号有数据统计权限')
            print(f'✓ 第四步：最近 30 天（{b0} ~ {end}）拉到 {len(arts0)} 篇'
                  + ('，这段时间没发文，属正常' if not arts0 else ''))
            for x in arts0[:8]:
                d = latest(x)
                t = x.get('title') or ''
                t = (t[:26] + '..') if len(t) > 26 else t
                print(f'     {x.get("ref_date")}  {t:<28} 阅读人数 {d.get("read_user")}')
            print('\n四项全过，可以跑正式的了：python3 wx_stats.py --commit')
            return 0

        print(f'拉取区间 {begin} ~ {end}')
        arts = fetch_articles(tok, begin, end)
        print(f'共 {len(arts)} 篇')
        rc = fetch_read_counts(tok, arts) if a.read_count else None
        rows = flatten(arts, rc)
        dailies = flatten_daily(arts)

    if not rows:
        print('\n没有数据。检查三件事：区间内是否发过文、账号是否已认证、end 是否 ≤ 昨天')
        return 0

    # ---- 打印汇总 ----
    print('\n接口返回（累计值，取最新统计日）：')
    print(f'  {"发文日":<12}{"标题":<26}{"阅读人数":>8}{"在看":>6}{"点赞":>6}{"分享":>6}{"收藏":>6}')
    for r in sorted(rows, key=lambda x: x['ref_date']):
        t = (r['title'][:24] + '..') if len(r['title']) > 24 else r['title']
        print(f'  {r["ref_date"]:<12}{t:<26}'
              f'{r["阅读人数"] or 0:>8}{r["在看"] or 0:>6}{r["点赞"] or 0:>6}'
              f'{r["分享"] or 0:>6}{r["收藏"] or 0:>6}')

    # 来源拆分占比，验证是否和后台一致
    for r in rows[:3]:
        # read_user 本身就等于 scene_desc='全部' 的人数，直接当分母
        total = r.get('阅读人数') or 0
        if not total:
            continue
        parts = [(s, r.get('来源_' + s) or 0) for s in SCENES if r.get('来源_' + s)]
        if not parts:
            continue
        s = '  '.join(f'{k}{v}（{v / total * 100:.1f}%）' for k, v in parts)
        print(f'\n  《{r["title"][:20]}》来源拆分：{s}')
        print('  注：各场景之和 > 全部人数是正常的，一个人从多个渠道进来会被各计一次')

    if a.out:
        write_csvs(rows, dailies, a.out)

    # ---- 写台账 ----
    if a.no_feishu:
        print('\n--no-feishu：只取数，跳过台账匹配。')
        return 0

    import deploy_api as A
    try:
        aid, sec = A.load_cred()
        ftok, _ = A.get_token(aid, sec)
    except SystemExit as e:
        print(f'\n⚠️ 飞书凭证不可用，无法写台账：\n{e}\n')
        print('  只想拿数据的话，加 --no-feishu --out ./wxdata 重跑一次')
        return 1
    hits, misses = match_rows(rows, fetch_records(ftok))

    stamp = int(dt.datetime.combine(end, dt.time(23, 0)).timestamp() * 1000)
    print(f'\n匹配台账（采集日 {end}）：')
    payloads = []
    for m in hits:
        f = m['rec']['fields']
        title = text_of(f.get('稿件标题'))
        vals = {k: m['row'].get(k) for k, _ in METRIC_MAP if m['row'].get(k) is not None}
        if m['row'].get('阅读次数') is not None:
            vals['阅读次数'] = m['row']['阅读次数']
        print(f"  ✓ {title[:26]:<28}{m['how']:<6}" +
              ' '.join(f'{k}{v}' for k, v in vals.items()))
        payloads.append((m['rec']['record_id'], vals, m['row']['msgid']))
    for r in misses:
        print(f"  ✗ 台账里没有：{r['title'][:40]}（{r['ref_date']}，msgid {r['msgid']}）")

    if not payloads:
        print('\n没有可写的行。')
        return 0

    if not a.commit:
        print(f'\n预览模式：将写 {len(payloads)} 条。确认无误加 --commit。')
        return 0

    ok = 0
    for rid, vals, _ in payloads:
        body = {'fields': dict(vals, **{COLLECT_FIELD: stamp})}
        try:
            A.http('PUT', f'/open-apis/bitable/v1/apps/{BASE}/tables/{TID}/records/{rid}', ftok, body)
            ok += 1
        except A.ApiError as e:
            print(f'  FAIL {rid} {e.code} {e.msg[:100]}')
    print(f'\n已写入 {ok}/{len(payloads)} 条，采集时间 {end}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except WxError as e:
        print(f'\n✗ 微信接口报错：{e}', file=sys.stderr)
        sys.exit(1)
