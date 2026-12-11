---
name: vivienne-benchmark-topic-router
description: Use when a user supplies a content topic or inspiration plus a content purpose and wants benchmark creator/structure matching, a short-video outline, or a spoken-word script. Trigger on `/对标选题`, “对标匹配”, “匹配博主结构”, “按这个选题选结构”, or requests to turn a topic into a script through a benchmark style.
---

# Benchmark Topic Router

Route a topic to the most suitable content structures, then separate selection, outline approval, and script generation into distinct gates. Work without Obsidian; treat a Wiki Link title as usable topic text when its note is unavailable.

## Load references progressively

1. Read `references/routing-rules.md` for every routing request.
2. Read `references/creator-index.md` to shortlist creators and cards.
3. During Top 3 routing, read only the shortlisted structure cards.
4. After the user selects an option, read that card and its creator's `expression-guide.md` completely.
5. Do not load all 34 cards unless the request genuinely requires a full-library audit.

## Accept input

Prefer this compact format:

```text
/对标选题 [[选题或灵感]]
内容目的：讲清干货，建立专业信任，引导咨询
```

Also accept plain text, a local note, or pasted material. `内容目的` may contain several goals. Do not require a target audience: infer likely audiences separately for each candidate. If purpose is missing, infer a conservative purpose from the request and state the assumption.

## Execute the gated workflow

### Gate 1: Recommend only Top 3

Match by task type, available evidence, implied audience, reasoning style, expression intensity, and conversion goal. Do not fabricate numerical match scores.

Return exactly three ranked candidates. Include for each:

1. 排名
2. 博主或表达体系
3. 结构卡
4. 匹配原因
5. 推荐角度
6. 自动匹配人群
7. 完整结构公式
8. 一个开头示例
9. 缺少的真实素材
10. 未排得更高的原因；第一名改写为主要风险

End with one recommendation and ask the user to reply `选1`、`选2` or `选3`. Do not produce an outline in this gate.

### Gate 2: Produce a seven-block outline

After selection, read the chosen structure card and expression guide. Output only:

1. 核心观点
2. 开头钩子
3. 幻觉或问题解释
4. 第一层推进
5. 第二层推进
6. 方法、案例或行动方案
7. 结尾判断与自然转化

Adapt block names when the card requires it, but keep seven blocks. Attach real material to the relevant block. Mark missing support as `待补真实素材`; do not invent it.

End by asking the user to revise the outline or reply `确认，生成逐字稿`.

### Gate 3: Generate the spoken-word script

Generate a full script only after explicit confirmation. Apply the chosen expression guide as abstract traits: attention engine, reasoning order, rhythm, and transition pattern. Never copy distinctive phrases, catchphrases, or imply that the referenced creator authored the text.

Preserve the user's facts and position. Use natural spoken Chinese, varied sentence length, concrete nouns and actions, and purposeful transitions. Avoid generic hype, empty parallelism, redundant summaries, and unsupported claims.

## Enforce factual discipline

- 禁止虚构个人经历、客户案例、数据、效果、引文或现场见闻。
- Label hypothetical examples as hypothetical.
- Mark gaps as `待补真实素材`.
- Verify unstable facts when tools are available; otherwise state what needs verification.
- Keep promotional conversion proportional to the purpose. Prefer a natural service boundary or next step over a hard sell.

## Handle edge cases

- If a Wiki Link note cannot be found, use its title as the topic; say that detailed matching is based on the title and supplied purpose.
- If the topic is too broad, still provide provisional Top 3 and identify the single missing fact that would most change the ranking.
- If no card fits well, say so and choose the closest cards with explicit limitations.
- If the user changes purpose or audience before selecting, rerun Top 3 instead of patching the old ranking.
- If the user asks directly for a script, still show a compact recommendation and ask for structure selection unless they explicitly waive the gated workflow.
