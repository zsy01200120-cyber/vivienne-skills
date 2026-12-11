#!/usr/bin/env python3
"""Audit normalized candidate JSON before workbook creation."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

REQUIRED = [
    "name", "platform", "partner_type", "audience_access_evidence",
    "recent_activity_evidence", "activity_status", "contact",
    "contact_confidence", "why_fit", "first_message", "second_message",
    "pilot", "risk_check", "source_url", "verified_at", "priority",
]

URL_RE = re.compile(r"^https?://", re.I)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path")
    parser.add_argument("--expected-count", type=int)
    args = parser.parse_args()

    path = Path(args.json_path)
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise SystemExit("Input must be a JSON array")

    errors, warnings = [], []
    if args.expected_count is not None and len(rows) != args.expected_count:
        errors.append(f"count={len(rows)} expected={args.expected_count}")

    keys = []
    contacts = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            errors.append(f"row {i}: not an object")
            continue
        missing = [k for k in REQUIRED if not str(row.get(k, "")).strip()]
        if missing:
            errors.append(f"row {i} {row.get('name','?')}: missing {', '.join(missing)}")
        key = (str(row.get("platform", "")).strip().lower(), str(row.get("name", "")).strip().lower())
        keys.append(key)
        contact = str(row.get("contact", "")).strip().lower()
        if contact and contact not in {"仅平台私信", "未公开", "官网入口"}:
            contacts.append(contact)
        urls = row.get("source_url", "")
        if isinstance(urls, list):
            valid = any(URL_RE.match(str(u).strip()) for u in urls)
        else:
            valid = any(URL_RE.match(u.strip()) for u in str(urls).split("\n") if u.strip())
        if not valid:
            errors.append(f"row {i} {row.get('name','?')}: no valid source URL")
        if str(row.get("priority", "")).upper() == "A":
            if "待" in str(row.get("activity_status", "")) or "无法" in str(row.get("activity_status", "")):
                errors.append(f"row {i} {row.get('name','?')}: A tier has unverified activity")
            if str(row.get("contact_confidence", "")) in {"仅平台私信", "未公开"}:
                errors.append(f"row {i} {row.get('name','?')}: A tier lacks public business route")
        if str(row.get("contact_confidence", "")) == "明确公开微信":
            ev = str(row.get("contact_evidence", ""))
            if not any(token in ev.lower() for token in ["微信", "加v", "商务v", "wechat", "二维码"]):
                errors.append(f"row {i} {row.get('name','?')}: WeChat lacks explicit evidence wording")
        if len(str(row.get("first_message", ""))) > 180:
            warnings.append(f"row {i} {row.get('name','?')}: first message is long")

    for key, count in Counter(keys).items():
        if key != ("", "") and count > 1:
            errors.append(f"duplicate candidate {key}: {count}")
    for contact, count in Counter(contacts).items():
        if count > 1:
            warnings.append(f"duplicate contact {contact}: {count}")

    report = {"rows": len(rows), "errors": errors, "warnings": warnings, "passed": not errors}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
