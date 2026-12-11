#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deploy_api.py —— 用「自建应用」的 App ID / Secret 直接调 REST 接口部署审稿台账。

适用场景：目标组织里没有安装 WorkBuddy 的飞书应用，lark-cli 连不上（例如换到另一个企业），
但你能在那个企业里自建一个应用并拿到 App ID + App Secret。

用法：
    # 1) 把凭证写进文件（两行）
    cat > /tmp/feishu_app.txt <<'EOF'
    app_id=YOUR_RESOURCE_ID
    app_secret=xxxxxxxxxxxxxxxx
    EOF

    # 2) 先自检：只换 token，不动任何数据
    python3 deploy_api.py --check

    # 3) 部署（新建一个 Base）
    python3 deploy_api.py --new-base --base-name "公众号稿件审核台账"

    # 4) 或者装进已有的 Base
    python3 deploy_api.py --base-token <base_token>

权限不够时会直接把飞书返回的「缺少哪个 scope」原文打出来，照着去后台勾即可。
"""
import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS_JSON = os.path.join(HERE, "schema", "fields.json")
WFS_JSON = os.path.join(HERE, "schema", "workflows.json")
def _resolve_cred_file():
    """凭证文件位置：环境变量 > ~/.workbuddy/secrets/ > /tmp（兼容老机器）"""
    env = os.environ.get("FEISHU_APP_FILE")
    if env:
        return env
    for p in (os.path.expanduser("~/.workbuddy/secrets/feishu_app.txt"),
              "/tmp/feishu_app.txt"):
        if os.path.exists(p):
            return p
    return os.path.expanduser("~/.workbuddy/secrets/feishu_app.txt")


CRED_FILE = _resolve_cred_file()
BASE = "https://open.feishu.cn"

C_OK, C_WARN, C_ERR, C_DIM, C_END = "\033[32m", "\033[33m", "\033[31m", "\033[2m", "\033[0m"


def log(msg):
    print(msg, flush=True)


# ---------- HTTP ----------

class ApiError(RuntimeError):
    def __init__(self, code, msg, path, body=None):
        super().__init__(f"[{code}] {msg}")
        self.code, self.msg, self.path, self.body = code, msg, path, body


def http_raw(method, path, token=None, body=None, timeout=60):
    """返回完整响应体（有些接口把结果放在顶层，而不是 data 里）。"""
    url = BASE + path
    data = None
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(raw)
        except Exception:
            raise ApiError(e.code, raw[:400], path)
        raise ApiError(j.get("code", e.code), j.get("msg", raw[:400]), path, j)
    try:
        j = json.loads(raw)
    except Exception:
        raise ApiError(-1, raw[:400], path)
    if j.get("code", 0) != 0:
        raise ApiError(j.get("code"), j.get("msg", ""), path, j)
    return j


def http(method, path, token=None, body=None, timeout=60):
    return http_raw(method, path, token, body, timeout).get("data", {})


# ---------- 凭证 ----------

def load_cred():
    if not os.path.exists(CRED_FILE):
        raise SystemExit(
            f"{C_ERR}找不到凭证文件 {CRED_FILE}{C_END}\n"
            "请在飞书开发者后台「凭证与基础信息」复制 App ID / App Secret，写成两行：\n"
            f"  app_id=cli_xxx\n  app_secret=xxx\n存到 {CRED_FILE}"
        )
    kv = {}
    for line in open(CRED_FILE, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip()
    if not kv.get("app_id") or not kv.get("app_secret"):
        raise SystemExit(f"{C_ERR}凭证文件缺 app_id 或 app_secret{C_END}")
    return kv["app_id"], kv["app_secret"]


def get_token(app_id, app_secret):
    j = http_raw("POST", "/open-apis/auth/v3/tenant_access_token/internal",
                 body={"app_id": app_id, "app_secret": app_secret})
    # 注意：这个接口的 token 在响应顶层，不在 data 里
    tok = j.get("tenant_access_token") or (j.get("data") or {}).get("tenant_access_token")
    if not tok:
        raise SystemExit(f"{C_ERR}没拿到 tenant_access_token：{ {k: v for k, v in j.items() if k != 'app_secret'} }{C_END}")
    return tok, j.get("expire", 0)


# ---------- 工具 ----------

def pick(d, *keys):
    for k in keys:
        if isinstance(d, dict) and d.get(k):
            return d[k]
    return None


def field_id_of(f):
    return pick(f, "field_id", "id")


def field_name_of(f):
    return pick(f, "field_name", "name")


REF_RE = re.compile(r"^\$\.([A-Za-z0-9_]+)\.@(.+)$")


def fill(node, table_name, fid):
    if isinstance(node, dict):
        return {k: (table_name if k == "table_name" and isinstance(v, str) else fill(v, table_name, fid))
                for k, v in node.items()}
    if isinstance(node, list):
        return [fill(x, table_name, fid) for x in node]
    if isinstance(node, str):
        m = REF_RE.match(node)
        if m:
            fn = m.group(2)
            if fn not in fid:
                raise RuntimeError(f"模板引用了不存在的字段：{fn}")
            return f"$.{m.group(1)}.{fid[fn]}"
    return node


# ---------- 部署步骤 ----------

def create_base(tok, name):
    """优先 bitable/v1（bitable:app 就够），失败退回 base/v3。"""
    try:
        d = http("POST", "/open-apis/bitable/v1/apps", tok, {"name": name})
        app = d.get("app") or {}
        bt = pick(app, "app_token") or pick(d, "app_token")
        log(f"{C_OK}✓ 建 Base（bitable/v1）：{name}{C_END}  token={bt}")
        return bt, d.get("default_table_id") or pick(app, "default_table_id")
    except ApiError as e:
        log(f"{C_WARN}· bitable/v1 建 Base 失败（{e.code} {e.msg[:80]}），改试 base/v3{C_END}")
        d = http("POST", "/open-apis/base/v3/bases", tok, {"name": name})
        bt = pick(d, "base_token") or pick(d.get("base") or {}, "base_token") or pick(d, "app_token")
        log(f"{C_OK}✓ 建 Base（base/v3）：{name}{C_END}  token={bt}")
        return bt, pick(d, "default_table_id") or pick((d.get("base") or {}), "default_table_id")


def ensure_table(tok, base_token, table_name, default_table_id=None):
    """返回 (table_id, is_new)。已有同名表就复用。"""
    try:
        d = http("GET", f"/open-apis/base/v3/bases/{base_token}/tables?limit=100", tok)
        for t in d.get("items") or d.get("tables") or []:
            nm = pick(t, "name", "table_name")
            if nm == table_name:
                tid = pick(t, "table_id", "id")
                log(f"{C_DIM}· 复用已有表「{table_name}」 {tid}{C_END}")
                return tid, False
    except ApiError as e:
        log(f"{C_WARN}· 列表读不到（{e.code}），改为直接建表{C_END}")

    body = {"name": table_name, "fields": [{"field_name": "稿件标题", "type": 1}]}
    try:
        d = http("POST", f"/open-apis/base/v3/bases/{base_token}/tables", tok, body)
    except ApiError:
        d = http("POST", f"/open-apis/bitable/v1/apps/{base_token}/tables", tok,
                 {"table": {"name": table_name, "fields": [{"field_name": "稿件标题", "type": 1}]}})
    tid = pick(d, "table_id") or pick(d.get("table") or {}, "table_id")
    log(f"{C_OK}✓ 建表：{table_name}{C_END}  {tid}")
    return tid, True


def read_fields(tok, base_token, tid):
    fid, types = {}, {}
    for path in (f"/open-apis/base/v3/bases/{base_token}/tables/{tid}/fields?limit=300",
                 f"/open-apis/bitable/v1/apps/{base_token}/tables/{tid}/fields?page_size=200"):
        try:
            d = http("GET", path, tok)
        except ApiError:
            continue
        for f in d.get("items") or d.get("fields") or []:
            n, i = field_name_of(f), field_id_of(f)
            if n and i:
                fid[n], types[n] = i, f.get("type")
        if fid:
            break
    return fid


def create_fields(tok, base_token, tid, existing):
    tpl = json.load(open(FIELDS_JSON, encoding="utf-8"))
    made, skipped, failed = 0, 0, []
    for f in tpl:
        name = f["name"]
        if name in existing:
            skipped += 1
            continue
        body = dict(f)
        try:
            d = http("POST", f"/open-apis/base/v3/bases/{base_token}/tables/{tid}/fields", tok, body)
            newid = pick(d, "field_id") or pick((d.get("field") or {}), "field_id")
            if newid:
                existing[name] = newid
            made += 1
            log(f"  {C_OK}+{C_END} {name}")
        except ApiError as e:
            # v3 不收就退回 bitable/v1 的写法（type 数字）
            try:
                v1 = to_v1(f)
                d = http("POST", f"/open-apis/bitable/v1/apps/{base_token}/tables/{tid}/fields", tok, v1)
                newid = pick(d, "field_id") or pick((d.get("field") or {}), "field_id")
                if newid:
                    existing[name] = newid
                made += 1
                log(f"  {C_OK}+{C_END} {name} {C_DIM}(v1){C_END}")
            except ApiError as e2:
                failed.append((name, f"{e.code}/{e.msg[:60]} » {e2.code}/{e2.msg[:60]}"))
                log(f"  {C_ERR}x{C_END} {name}  {e.code} {e.msg[:80]} | v1: {e2.msg[:80]}")
    log(f"{C_OK}✓ 字段：新建 {made}，已有 {skipped}，失败 {len(failed)}{C_END}")
    if failed:
        for n, m in failed:
            log(f"  {C_ERR}失败{C_END} {n}: {m}")
    return existing, failed


def to_v1(f):
    """把 v3 风格的字段定义翻译成 bitable/v1 的写法。"""
    t = f["type"]
    m = {"text": 1, "number": 2, "select": 3, "multi_select": 4, "datetime": 5,
         "checkbox": 7, "user": 11, "phone": 13, "url": 15, "attachment": 17,
         "auto_number": 1005}
    out = {"field_name": f["name"]}
    if t == "text" and (f.get("style") or {}).get("type") == "url":
        out["type"] = 15
        return out
    if t == "formula":
        out["type"] = 20
        out["property"] = {"formula_expression": (f.get("expression") or f.get("formula")
                                                  or (f.get("style") or {}).get("expression") or "")}
        return out
    out["type"] = m.get(t, 1)
    if t in ("select", "multi_select"):
        out["property"] = {"options": [{"name": o["name"]} for o in f.get("options") or []]}
    elif t == "auto_number":
        rules = (f.get("style") or {}).get("rules") or []
        out["property"] = {"auto_serial": {"type": "auto_increment_number"}}
        if rules:
            out["property"] = {"auto_serial": {"type": "custom", "options": [
                {"type": "text", "value": r.get("text")} if r["type"] == "text"
                else {"type": "created_time", "value": r.get("date_format", "yyyyMMdd")}
                if r["type"] == "created_time"
                else {"type": "auto_increment_number", "value": r.get("length", 3)}
                for r in rules]}}
    elif t == "datetime":
        out["property"] = {"date_formatter": (f.get("style") or {}).get("format", "yyyy/MM/dd")}
    elif t == "user":
        out["property"] = {"multiple": bool(f.get("multiple"))}
    if f.get("description"):
        out["description"] = {"text": f["description"]}
    return out


def create_workflows(tok, base_token, table_name, fid):
    tpls = json.load(open(WFS_JSON, encoding="utf-8"))
    made = []
    for t in tpls:
        body = {"client_token": f"gzh-{t['key']}-{os.getpid()}",
                "title": t["title"], "steps": fill(t["steps"], table_name, fid)}
        try:
            d = http("POST", f"/open-apis/base/v3/bases/{base_token}/workflows", tok, body)
        except ApiError as e:
            log(f"{C_ERR}x 流程「{t['title']}」创建失败：{e.code} {e.msg[:160]}{C_END}")
            made.append((t["title"], None))
            continue
        wid = pick(d, "workflow_id") or pick((d.get("workflow") or {}), "workflow_id")
        ok = False
        try:
            http("PATCH", f"/open-apis/base/v3/bases/{base_token}/workflows/{wid}/enable", tok, {})
            ok = True
        except ApiError as e:
            log(f"{C_WARN}  流程已建但启用失败：{e.code} {e.msg[:100]}{C_END}")
        log(f"{C_OK}✓ 流程：{t['title']}{C_END}  {wid}{'（已启用）' if ok else ''}")
        made.append((t["title"], wid))
    return made


def set_public(tok, base_token):
    """把 Base 分享设置为组织内可编辑，否则别人点卡片按钮没反应。"""
    for body in ({"link_share_entity": "tenant_editable"}, {"external_access_entity": "open"}):
        try:
            http("PATCH", f"/open-apis/drive/v1/permissions/{base_token}/public?type=bitable", tok, body)
            log(f"{C_OK}✓ 分享权限：组织内可编辑{C_END}")
            return True
        except ApiError as e:
            log(f"{C_WARN}· 设分享权限失败（{e.code} {e.msg[:80]}）{C_END}")
    return False


def main():
    ap = argparse.ArgumentParser(description="用自建应用凭证部署审稿台账")
    ap.add_argument("--new-base", action="store_true", help="新建一个 Base")
    ap.add_argument("--base-name", default="公众号稿件审核台账")
    ap.add_argument("--base-token", help="装进已有 Base")
    ap.add_argument("--table-name", default="稿件审核")
    ap.add_argument("--check", action="store_true", help="只验证凭证，不动数据")
    ap.add_argument("--no-public", action="store_true", help="不自动设组织内可编辑")
    a = ap.parse_args()

    app_id, app_secret = load_cred()
    log(f"{C_DIM}· 应用 {app_id}{C_END}")
    tok, exp = get_token(app_id, app_secret)
    log(f"{C_OK}✓ 凭证有效，tenant_access_token 已获取（有效期 {exp}s）{C_END}")
    if a.check:
        log(f"{C_DIM}· 自检结束，未写入任何数据{C_END}")
        return 0

    if a.base_token:
        base_token = a.base_token
        log(f"{C_DIM}· 目标 Base：{base_token}{C_END}")
    elif a.new_base:
        base_token, _ = create_base(tok, a.base_name)
    else:
        raise SystemExit("请指定 --new-base 或 --base-token")

    tid, is_new = ensure_table(tok, base_token, a.table_name)
    existing = read_fields(tok, base_token, tid)
    existing, failed = create_fields(tok, base_token, tid, existing)
    if failed:
        log(f"{C_WARN}· 有 {len(failed)} 个字段没建成功，流程可能引用不到这些列{C_END}")

    # 回读一遍，确保拿到真实 field_id
    fid = read_fields(tok, base_token, tid)
    log(f"{C_DIM}· 回读字段 {len(fid)} 个{C_END}")
    make_workflows = [k for k in fid]
    made = create_workflows(tok, base_token, a.table_name, fid)
    if not a.no_public:
        set_public(tok, base_token)

    log("\n" + "=" * 56)
    log(f"Base token : {base_token}")
    log(f"Table id   : {tid}")
    log(f"流程 {sum(1 for _, w in made if w)}/{len(made)} 条已建立")
    log("打开方式：飞书云空间里找「" + a.base_name + "」，或用链接")
    log(f"  https://<你的域名>.feishu.cn/base/{base_token}")
    log("=" * 56)
    return 0


def explain(e):
    """把飞书的错误原文翻成人话，尤其是「缺哪个 scope」。"""
    log(f"\n{C_ERR}接口报错：{e.path}{C_END}")
    log(f"{C_ERR}  code={e.code}  msg={e.msg}{C_END}")
    if e.code in (10003, 10014):
        log(f"{C_WARN}  → App ID / App Secret 不对，或应用已被停用。回后台重新复制。{C_END}")
    if e.code in (99991672, 99991663, 99991661) or "scope" in (e.msg or "").lower():
        log(f"{C_WARN}  → 应用权限不够，需要去「权限管理」开通。飞书要求的具体 scope：{C_END}")
        b = e.body or {}
        viol = (((b.get("error") or {}).get("permission_violations")) or [])
        for v in viol:
            log(f"      {v.get('subject_name') or v.get('subject')}  ->  {v.get('scope')}")
        if not viol:
            m = re.search(r"required:?\s*\[([^\]]+)\]", e.msg or "")
            if m:
                log(f"      {m.group(1)}")
        log(f"{C_WARN}  勾完权限后必须「创建版本 → 发布」才生效。{C_END}")
    if e.code == 99991663:
        log(f"{C_WARN}  → 也可能是应用还没在目标组织里安装/发布。{C_END}")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ApiError as err:
        explain(err)
        sys.exit(1)
