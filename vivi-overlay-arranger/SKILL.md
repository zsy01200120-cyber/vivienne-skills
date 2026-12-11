---
name: vivi-overlay-arranger
description: Use when a QC-passed SRT must become a Vivi Studio overlay arrangement without writing motion-card code.
---

# Vivi Overlay Arranger

Turn real subtitle timing into a restrained, editable overlay project. The generated catalog is the only allowed card inventory.

## Inputs and outputs

If the user 只提供 SRT, proceed without asking for an explanation. Default to 1920×1080, 30 fps, light theme, `vivi-fresh`, and the project font unless the user supplied supported preferences.

Create exactly these sibling artifacts:

- `segment-plan.md`: semantic groups, visual purpose, selected card, placement, and timing rationale.
- `overlay.json`: a version-1 project matching [the schema contract](references/overlay-schema.md).
- `lint-report.json`: the final machine lint result after repairs.

## Workflow

1. Parse every SRT cue. Stop with a clear timing error for malformed timecodes, overlaps that change meaning, empty cues, or non-increasing ranges; never estimate timing from word count.
2. Group adjacent cues into semantic segments. Give each segment one argument, short label, and primary visual beat; do not make one card per subtitle line.
3. Read `assets/card-catalog.json`. Select only listed IDs and honor each card's timing, defaults, parameter constraints, and capabilities.
4. Arrange cards around the declared presenter safe zone. Keep text and opaque panels outside it. Allow at most one hero card at a time; supporting elements must not compete with it.
5. Write `segment-plan.md`, then `overlay.json`. IDs must be stable and unique, frames must derive from SRT timestamps and project fps, and every card must belong to an existing track and semantic segment.
6. Run `npm run lint:overlay -- overlay.json lint-report.json`. Read [lint meanings](references/lint-rules.md), 修复 the JSON, and rerun the same command until `blocking` is 0（阻断为 0）。
7. `lintOff` may preserve only an ignorable warning. Each entry requires an exact rule code, a concrete reason, and a card ID when scoped to a card. Never suppress schema, unknown-card, timing, resource-readiness, transparency, or deterministic-clock failures.

## Boundaries

- 不得创建或修改 TSX/.tsx、CSS/.css、registry、card catalog, or application code during episode arrangement.
- Do not call the renderer or export a MOV; arrangement ends with the three files above.
- Do not invent card IDs, arbitrary colors, fonts, remote assets, or placeholder media paths.
- Do not claim completion if JSON import fails or lint reports any blocking issue.
- 赶时间或用户要求新卡也不例外：选择 catalog 中最接近的卡；新卡开发必须另开任务。
