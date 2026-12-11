#!/usr/bin/env python3
"""选题台账：保存带证据的选题提案与真实反馈。

用法：
  python3 topics.py list
  python3 topics.py add /绝对路径/proposals.json
  python3 topics.py feedback 2026-11-09-01 adopted --note "用户原话与日期"
  python3 topics.py --home /临时目录 list      # 测试用，不污染真实台账
"""
import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows 没有 fcntl，退化为无锁
    fcntl = None

DEFAULT_HOME = Path(os.environ.get("DOUYIN_RADAR_HOME", "~/.local/share/douyin-topic-radar")).expanduser()

REQUIRED = ["id", "title", "audience_problem", "deliverable", "fit", "validation", "novelty"]


class Fail(Exception):
    pass


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@contextlib.contextmanager
def ledger(home):
    home = Path(home).expanduser()
    home.mkdir(parents=True, exist_ok=True)
    path = home / "topics.json"
    lock = open(home / ".topics.lock", "a")
    try:
        if fcntl:
            fcntl.flock(lock, fcntl.LOCK_EX)
        data = read(path) if path.exists() else {"schema_version": 1, "topics": [], "feedback": []}
        yield data
        save(path, data)
    finally:
        lock.close()


def check_evidence(refs):
    if not isinstance(refs, list) or not refs:
        raise Fail("evidence_required")
    for ref in refs:
        if not isinstance(ref, dict):
            raise Fail("invalid_evidence_reference")
        run = ref.get("run")
        url = ref.get("url")
        if not run and not url:
            raise Fail("evidence_needs_url_or_run")
        if run:
            p = Path(run)
            if not p.is_absolute() or not p.is_file() or p.name != "evidence.json":
                raise Fail("absolute_evidence_file_required")
            ev = read(p)
            if ref.get("video_id") and not any(v.get("id") == ref["video_id"] for v in ev.get("videos", [])):
                raise Fail("unknown_video_evidence")


def add(home, items):
    if not isinstance(items, list) or not items:
        raise Fail("nonempty_topic_array_required")
    with ledger(home) as data:
        ids = {t["id"] for t in data["topics"]}
        keys = {(t["audience_problem"].strip(), t["deliverable"].strip()) for t in data["topics"]}
        for item in items:
            for field in REQUIRED:
                if not isinstance(item.get(field), str) or not item[field].strip():
                    raise Fail("missing_" + field)
            outline = item.get("outline")
            if not isinstance(outline, list) or len(outline) < 3:
                raise Fail("outline_requires_three_steps")
            check_evidence(item.get("evidence"))
            key = (item["audience_problem"].strip(), item["deliverable"].strip())
            if item["id"] in ids or key in keys:
                raise Fail("duplicate_topic")
            ids.add(item["id"])
            keys.add(key)
            data["topics"].append(dict(item, status="proposed", proposed_at=now()))
    return {"added": len(items)}


def feedback(home, ident, status, note):
    if status not in ("adopted", "rejected", "published"):
        raise Fail("invalid_status")
    if not (note or "").strip():
        raise Fail("user_feedback_source_required")
    with ledger(home) as data:
        item = next((t for t in data["topics"] if t["id"] == ident), None)
        if item is None:
            raise Fail("unknown_topic")
        data["feedback"].append({"id": ident, "status": status, "note": note,
                                 "source": "user_report_unverified", "at": now()})
        item["status"] = status
    return {"id": ident, "status": status}


def main():
    if os.name == "posix":
        os.umask(0o077)
    ap = argparse.ArgumentParser(description="选题台账")
    ap.add_argument("--home", default=str(DEFAULT_HOME))
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    p = sub.add_parser("add")
    p.add_argument("json_file")
    p = sub.add_parser("feedback")
    p.add_argument("id")
    p.add_argument("status", choices=["adopted", "rejected", "published"])
    p.add_argument("--note", required=True)
    args = ap.parse_args()

    try:
        if args.command == "add":
            out = add(Path(args.home), read(args.json_file))
        elif args.command == "feedback":
            out = feedback(Path(args.home), args.id, args.status, args.note)
        else:
            path = Path(args.home).expanduser() / "topics.json"
            out = read(path) if path.exists() else {"topics": [], "feedback": []}
    except Fail as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2
    except Exception:
        print(json.dumps({"error": "invalid_local_input_or_io_error"}, ensure_ascii=False))
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
