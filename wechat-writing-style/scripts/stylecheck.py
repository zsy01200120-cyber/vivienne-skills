#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公众号写作风格预检（通用版）

用法：
    python3 stylecheck.py 稿件.md
    python3 stylecheck.py 稿件.md --min 2500 --max 3500
    python3 stylecheck.py 稿件.md --segments 15,25,30,30 --tolerance 5
    python3 stylecheck.py 稿件.md --json
    python3 stylecheck.py 稿件.md --require-disclaimer

判三类：阻断（不发）、提示（要人看）、通过。
有阻断时退出码 1，否则 0。
"""

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

HAN = re.compile(r"[\u4e00-\u9fa5]")

BANNED_WORDS = [
    "必涨", "稳赚", "翻倍", "财富自由", "躺赚", "暴富",
    "家人们", "老铁", "兄弟们", "干货", "秘籍", "绝招",
    "强烈推荐", "重点关注",
]

BANNED_PATTERNS = [
    (r"不是[^。！？\n]{0,40}而是", "先否定后肯定（不是…而是）"),
    (r"并非[^。！？\n]{0,40}而是", "先否定后肯定（并非…而是）"),
    (r"不在于[^。！？\n]{0,40}而在于", "先否定后肯定（不在于…而在于）"),
    (r"靠的不是[^。！？\n]{0,30}是", "先否定后肯定（靠的不是…）"),
]

PLACEHOLDERS = [
    "待填", "待补", "待替换", "待定", "待确认", "TODO", "TBD",
    "示例案例", "[待", "（待", "(待",
]

FAKE_FIRST_PERSON = [
    "我见过", "我遇到", "我碰到", "有个客户", "有位客户", "一位读者",
    "我一个朋友", "我有个朋友", "我们陪伴", "上个月有个", "之前有个",
]

SOURCE_WORDS = [
    "来源", "据", "年报", "公告", "指数", "统计", "公开资料", "数据",
    "口径", "假设", "计算", "测算", "口径为", "据统计",
]

# 常见抽象词/术语。原文用词优先保留，但要检查首现有没有解释。
DEFAULT_TERMS = [
    "位置", "认知", "维度", "底层逻辑", "结构性", "体系", "框架", "本质",
]

EXPLAIN_MARKERS = ["指", "也就是", "即", "叫它", "说的是", "意思是", "就是", "本篇", "这里说"]


def han(s: str) -> int:
    return len(HAN.findall(s))


def strip_frontmatter(text: str) -> str:
    text = text.replace("\r\n", "\n")
    if text.startswith("---"):
        m = re.match(r"^---\n.*?\n---\n", text, re.S)
        if m:
            return text[m.end():]
    return text


def strip_img(text: str) -> str:
    return re.sub(r"【配图[^】]*】", "", text)


def split_sentences(text: str):
    text = strip_img(text)
    out = []
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("---") or line.startswith("|"):
            continue
        for s in re.split(r"(?<=[。！？])", line):
            s = s.strip()
            if han(s) > 0:
                out.append(s)
    return out


def split_blocks(text: str):
    out = []
    for b in re.split(r"\n\s*\n", text):
        b = strip_img(b).strip()
        if not b or b.startswith("#") or b.startswith("---") or set(b) <= {"-", " "}:
            continue
        if b.startswith("|") or b.startswith(">"):
            continue
        out.append(b)
    return out


def check(args):
    path = Path(args.file)
    raw = path.read_text(encoding="utf-8")
    body = strip_frontmatter(raw)

    result = {"file": path.name, "block": [], "warn": [], "pass": []}

    # 1. 字数
    total = han(strip_img(re.sub(r"(?m)^#{1,6}\s*", "", body)))
    result["info_words"] = total
    if total < args.min:
        result["block" if args.strict_words else "warn"].append(
            f"字数 {total}，低于下限 {args.min}（差 {args.min - total}）")
    elif total > args.max:
        result["block"].append(f"字数 {total}，超过上限 {args.max}（超 {total - args.max}）")
    else:
        result["pass"].append(f"字数 {total}，落在 {args.min}—{args.max}")

    # 2. 标题结构
    h2 = re.findall(r"(?m)^##\s+(.+)$", body)
    h3 = re.findall(r"(?m)^###\s+(.+)$", body)
    if len(h2) != 4:
        result["warn"].append(f"二级标题 {len(h2)} 个，风格默认 4 个")
    else:
        result["pass"].append("二级标题 4 个")
    result["info_h2"] = h2
    result["info_h3_count"] = len(h3)

    # 3. 四段比例
    body2 = re.sub(r"(?m)^#\s+.*$", "", body)
    parts = re.split(r"(?m)^##\s+", body2)
    if len(parts) >= 2:
        segs = parts[1:]
        segs[0] = parts[0] + segs[0]
        counts = [han(strip_img(p)) for p in segs]
        total_seg = sum(counts) or 1
        ratios = [round(c / total_seg * 100, 1) for c in counts]
        result["info_ratios"] = ratios
        target = [float(x) for x in args.segments.split(",")]
        if len(ratios) == len(target):
            bad = [(i + 1, r, t) for i, (r, t) in enumerate(zip(ratios, target)) if abs(r - t) > args.tolerance]
            if bad:
                for i, r, t in bad:
                    result["warn"].append(f"第{i}段占比 {r}%，目标 {t}%（偏离 {r - t:+.1f}）")
            else:
                result["pass"].append("四段比例 " + " / ".join(f"{r}" for r in ratios) + "，全在容差内")
        else:
            result["warn"].append(f"段落数 {len(ratios)}，与目标段数 {len(target)} 不一致，跳过比例判定")

    # 4. 句长
    sents = split_sentences(body)
    if sents:
        lens = [han(s) for s in sents]
        med = statistics.median(lens)
        mx = max(lens)
        result["info_sentence_median"] = med
        result["info_sentence_max"] = mx
        if not (15 <= med <= 22):
            result["warn"].append(f"句长中位 {med}，风格区间 15—22")
        else:
            result["pass"].append(f"句长中位 {med}")
        if mx > 45:
            long_s = [s for s in sents if han(s) == mx][0]
            result["warn"].append(f"最长句 {mx} 字（上限 45）：{long_s[:40]}")
        else:
            result["pass"].append(f"最长句 {mx}")

    # 5. 段长
    blocks = split_blocks(body)
    if blocks:
        blens = [han(b) for b in blocks]
        over = [(b, han(b)) for b in blocks if han(b) > 80]
        result["info_block_max"] = max(blens)
        if over:
            for b, n in over[:5]:
                result["warn"].append(f"单段 {n} 字，超 80：{b[:30]}…")
            if len(over) > 5:
                result["warn"].append(f"…另有 {len(over) - 5} 段超 80")
        else:
            result["pass"].append(f"段长峰值 {max(blens)}，无超 80 字段")

    # 6. 禁用词
    hit = [w for w in BANNED_WORDS if w in body]
    if hit:
        result["block"].append("禁用词命中：" + "、".join(hit))
    else:
        result["pass"].append("禁用词 0")

    # 7. 禁用句式
    pat_hit = []
    for pat, label in BANNED_PATTERNS:
        for m in re.finditer(pat, body):
            pat_hit.append(f"{label}：「{m.group(0)[:30]}」")
    if pat_hit:
        result["block"].extend(pat_hit[:5])
        if len(pat_hit) > 5:
            result["warn"].append(f"…另有 {len(pat_hit) - 5} 处对照句")
    else:
        result["pass"].append("对照句式 0")

    # 8. 占位符
    ph = []
    for w in PLACEHOLDERS:
        if w in body:
            ph.append(w)
    if re.search(r"\bX{2,}\b", body):
        ph.append("XX 占位")
    if ph:
        result["block"].append("占位符未清：" + "、".join(sorted(set(ph))))
    else:
        result["pass"].append("占位符 0")

    # 9. 文前三行
    head = ""
    m = re.search(r"(?m)^#\s+.+$", body)
    if m:
        after = body[m.end():]
        nxt = re.search(r"(?m)^##\s+", after)
        head = after[: nxt.start()] if nxt else after
    head_clean = "\n".join(
        l for l in strip_img(head).split("\n")
        if l.strip() and not l.strip().startswith(">")
    )
    head_n = han(head_clean)
    result["info_head"] = head_n
    if head_n == 0:
        result["warn"].append("文前三行缺失（H1 之后到第一个二级标题之间没有正文）")
    elif head_n > 100:
        result["warn"].append(f"文前三行 {head_n} 字，超 100")
    else:
        result["pass"].append(f"文前三行 {head_n} 字")

    # 10. 术语首现解释
    flat = strip_img(body)
    term_miss = []
    for term in (args.terms.split(",") if args.terms else DEFAULT_TERMS):
        i = flat.find(term)
        if i < 0:
            continue
        window = flat[i: i + 80]
        if not any(k in window for k in EXPLAIN_MARKERS):
            ctx = flat[max(0, i - 10): i + 30].replace("\n", " ")
            term_miss.append(f"「{term}」首现后 80 字内无解释：…{ctx}…")
    if term_miss:
        for t in term_miss[:6]:
            result["warn"].append(t)
        if len(term_miss) > 6:
            result["warn"].append(f"…另有 {len(term_miss) - 6} 个术语首现未解释")
    else:
        result["pass"].append("术语首现均有解释（按内置词表）")

    # 11. 数字句无来源
    no_src = []
    for s in sents:
        if re.search(r"\d", s) and re.search(r"%|万|亿|元|倍|吨|人|家|个点", s):
            nums = re.findall(r"\d[\d,.]*", s)
            if nums and all(re.fullmatch(r"(19|20)\d{2}", n) for n in nums):
                continue  # 年份不算数据
            if not any(w in s for w in SOURCE_WORDS):
                no_src.append(s[:36])
    if no_src:
        for s in no_src[:5]:
            result["warn"].append(f"数字句未见来源词：{s}")
        if len(no_src) > 5:
            result["warn"].append(f"…另有 {len(no_src) - 5} 句")
    else:
        result["pass"].append("数字句均带来源词")

    # 12. 第一人称编造信号
    fp = [w for w in FAKE_FIRST_PERSON if w in body]
    if fp:
        result["warn"].append(
            "第一人称见闻需确认是否作者真实经历：" + "、".join(fp) + "（代写时一律改泛指）")
    else:
        result["pass"].append("无替作者编见闻的句式")

    # 13. 免责/风险提示
    has_disc = bool(re.search(r"不构成.{0,6}建议|投资有风险|市场有风险|仅供参考", body))
    if has_disc:
        result["pass"].append("文末有风险提示/免责表述（需再逐字核对定稿）")
    elif args.require_disclaimer:
        result["block"].append("缺少免责声明（--require-disclaimer 已开启）")
    else:
        result["warn"].append("未见免责/风险提示表述，按账号要求补")

    # 14. 来源核对表
    sibling = list(path.parent.glob("*来源核对表*"))
    if sibling:
        result["pass"].append("同目录已附来源核对表")
    else:
        result["warn"].append("同目录未见来源核对表（换过案例或用了外部数字时必须有）")

    result["counts"] = {
        "block": len(result["block"]),
        "warn": len(result["warn"]),
        "pass": len(result["pass"]),
    }
    return result


def render(r):
    print("=" * 56)
    print(f"预检：{r['file']}")
    print("=" * 56)
    if "info_words" in r:
        print(f"汉字        {r['info_words']}")
    if "info_head" in r:
        print(f"文前字数    {r['info_head']}")
    if "info_ratios" in r:
        print("四段占比    " + " / ".join(f"{x}%" for x in r["info_ratios"]))
    if "info_sentence_median" in r:
        print(f"句长        中位 {r['info_sentence_median']}，最长 {r['info_sentence_max']}")
    if "info_block_max" in r:
        print(f"段长峰值    {r['info_block_max']}")
    print()
    for tag, items in (("阻断", r["block"]), ("提示", r["warn"]), ("通过", r["pass"])):
        if not items:
            continue
        print(f"--- {tag}（{len(items)}）")
        for it in items:
            print(f"  [{tag}] {it}")
    print("-" * 56)
    c = r["counts"]
    if c["block"]:
        print(f"结论：阻断 {c['block']} 项，不可发布。修完重跑。")
    elif c["warn"]:
        print(f"结论：无阻断，{c['warn']} 项提示需人工判定。")
    else:
        print("结论：全部通过。")


def main():
    ap = argparse.ArgumentParser(description="公众号写作风格预检（通用版）")
    ap.add_argument("file")
    ap.add_argument("--min", type=int, default=2500, dest="min")
    ap.add_argument("--max", type=int, default=3500, dest="max")
    ap.add_argument("--segments", default="15,25,30,30")
    ap.add_argument("--tolerance", type=float, default=5.0)
    ap.add_argument("--terms", default="", help="自定义术语词表，逗号分隔；留空用内置")
    ap.add_argument("--require-disclaimer", action="store_true")
    ap.add_argument("--strict-words", action="store_true", help="字数偏少也判阻断")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args()

    if not Path(args.file).exists():
        print(f"文件不存在：{args.file}", file=sys.stderr)
        return 2

    r = check(args)
    if args.as_json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        render(r)
    return 1 if r["counts"]["block"] else 0


if __name__ == "__main__":
    sys.exit(main())
