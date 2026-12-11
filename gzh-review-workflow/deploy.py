#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公众号审稿流程 · 一键部署

把 skill 里的字段模板 + 四条流程模板，装到目标飞书 Base 上。
换机器、换企业都能跑：字段 id / 选项 id 由脚本按「名字」现查现填。

用法：
  python3 deploy.py --base-token bascnXXXX            # 装进已有的 Base
  python3 deploy.py --new-base                        # 新建一个 Base 再装
  python3 deploy.py --base-token xxx --dry-run        # 只打印，不写
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS_JSON = os.path.join(HERE, "schema", "fields.json")
WFS_JSON = os.path.join(HERE, "schema", "workflows.json")
LARK = os.environ.get("LARK_CLI", "lark-cli")

C_OK, C_DIM, C_ERR, C_END = "\033[32m", "\033[2m", "\033[31m", "\033[0m"


def log(msg):
    print(msg, flush=True)


def run(args, dry=False):
    if dry:
        log(f"{C_DIM}[dry-run] {LARK} " + " ".join(args[:4]) + f" … ({len(args)} args){C_END}")
        return {"ok": True, "data": {}}
    p = subprocess.run([LARK] + args, capture_output=True, text=True)
    out = p.stdout.strip()
    if not out:
        raise RuntimeError(f"命令无输出（exit={p.returncode}）：{p.stderr.strip()[:400]}")
    try:
        r = json.loads(out)
    except json.JSONDecodeError:
        raise RuntimeError(f"返回不是 JSON：{out[:400]}")
    if not r.get("ok", False):
        raise RuntimeError(json.dumps(r, ensure_ascii=False)[:800])
    return r


# ---------- 1. 建 Base / 建表 ----------

def ensure_base(args):
    fields = json.load(open(FIELDS_JSON))
    if args.base_token:
        return args.base_token, None
    r = run(["base", "+base-create",
             "--name", args.base_name,
             "--table-name", args.table_name,
             "--fields", json.dumps(fields, ensure_ascii=False)], args.dry_run)
    d = r.get("data", {})
    b = d.get("base") or d  # 返回结构可能嵌一层 base
    token = b.get("base_token") or d.get("base_token") or d.get("app_token")
    if not token:
        if args.dry_run:
            token = "<dry-run-token>"
        else:
            raise RuntimeError("建 Base 没拿到 token，返回：" + json.dumps(d, ensure_ascii=False)[:300])
    log(f"{C_OK}✓ 新建 Base：{args.base_name}  token={token}{C_END}")
    return token, b.get("url") or d.get("url") or d.get("base_url")


def table_exists(base_token, name, dry=False):
    r = run(["base", "+table-list", "--base-token", base_token], dry)
    items = r.get("data", {}).get("items") or r.get("data", {}).get("tables") or []
    for t in items:
        if t.get("name") == name:
            return t.get("table_id") or t.get("id")
    return None


def ensure_table(base_token, table_name, dry=False):
    tid = table_exists(base_token, table_name, dry)
    if tid:
        log(f"{C_DIM}· 表「{table_name}」已存在，跳过建表（{tid}）{C_END}")
        return tid
    fields = json.load(open(FIELDS_JSON))
    r = run(["base", "+table-create", "--base-token", base_token,
             "--name", table_name,
             "--fields", json.dumps(fields, ensure_ascii=False)], dry)
    d = r.get("data", {})
    tid = d.get("table_id") or d.get("id")
    log(f"{C_OK}✓ 建表「{table_name}」{C_END}  {tid}")
    return tid


# ---------- 2. 字段 id / 选项 id 现查 ----------

def build_maps(base_token, table_id, dry=False):
    r = run(["base", "+field-list", "--base-token", base_token, "--table-id", table_id], dry)
    items = r.get("data", {}).get("items") or r.get("data", {}).get("fields") or []
    return {f["name"]: f["id"] for f in items}


# ---------- 3. 把模板里的字段名换成 id ----------

REF_RE = re.compile(r"^\$\.([A-Za-z0-9_]+)\.@(.+)$")


def fill(node, table_name, fid):
    if isinstance(node, dict):
        return {
            k: (table_name if k == "table_name" and isinstance(v, str) else fill(v, table_name, fid))
            for k, v in node.items()
        }
    if isinstance(node, list):
        return [fill(x, table_name, fid) for x in node]
    if isinstance(node, str):
        m = REF_RE.match(node)
        if m:
            fn = m.group(2)
            if fn not in fid:
                raise RuntimeError(f"模板引用了不存在的字段：{fn}（目标表里没有这一列）")
            return f"$.{m.group(1)}.{fid[fn]}"
    return node


# ---------- 4. 建流程 ----------

def deploy_workflows(base_token, table_name, fid, dry=False):
    tpls = json.load(open(WFS_JSON))
    made = []
    for t in tpls:
        body = {
            "client_token": f"gzh-{t['key']}-{os.getpid()}",
            "title": t["title"],
            "status": "enabled",
            "steps": fill(t["steps"], table_name, fid),
        }
        r = run(["base", "+workflow-create", "--base-token", base_token,
                 "--json", json.dumps(body, ensure_ascii=False)], dry)
        wid = r.get("data", {}).get("workflow_id")
        log(f"{C_OK}✓ 流程：{t['title']}{C_END}  {wid}")
        if wid and not dry:
            run(["base", "+workflow-enable", "--base-token", base_token,
                 "--workflow-id", wid], dry)
        made.append((t["title"], wid))
    return made


def main():
    ap = argparse.ArgumentParser(description="公众号审稿流程一键部署")
    ap.add_argument("--base-token", default="", help="目标 Base token；不填则配合 --new-base 新建")
    ap.add_argument("--new-base", action="store_true", help="新建一个 Base（需配合 --base-name）")
    ap.add_argument("--base-name", default="公众号稿件审核台账")
    ap.add_argument("--table-name", default="稿件审核")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if not a.base_token and not a.new_base:
        ap.error("要么给 --base-token，要么加 --new-base 新建一个")

    log("── 1/4 目标 Base ──")
    base_token, url = ensure_base(a)

    log("── 2/4 建表 + 28 个字段 ──")
    tid = ensure_table(base_token, a.table_name, a.dry_run)

    log("── 3/4 回读字段 id / 选项 id ──")
    fid = build_maps(base_token, tid, a.dry_run)
    if not a.dry_run:
        log(f"{C_DIM}· 回读字段 {len(fid)} 个{C_END}")
    need = [f["name"] for f in json.load(open(FIELDS_JSON))]
    if a.dry_run and not fid:  # 干跑时用假 id 走一遍替换逻辑，验证模板没写错
        fid = {n: f"fldDRY{i:05d}" for i, n in enumerate(need)}
    lack = [n for n in need if not a.dry_run and n not in fid]
    if lack:
        raise RuntimeError(f"字段没建全：{lack}")

    log("── 4/4 装四条流程 ──")
    made = deploy_workflows(base_token, a.table_name, fid, a.dry_run)

    log("")
    log(f"{C_OK}全部完成{C_END}")
    log(f"  Base token : {base_token}")
    if url:
        log(f"  打开       : {url}")
    log(f"  表         : {a.table_name}")
    for title, wid in made:
        log(f"  · {title}  {wid or ''}")
    log("")
    log("下一步：把三位审核人的飞书账号填进「一审人/二审人/三审人」三列，")
    log("        发一行测试稿件，流程就会开始推卡片。")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"{C_ERR}✗ {e}{C_END}")
        sys.exit(1)
