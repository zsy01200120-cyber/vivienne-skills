# Arrangement lint meanings

The lint report is authoritative. Repair by issue `code`, not by matching message wording.

## Blocking families

- Schema and identity: invalid project fields, unknown card IDs, invalid parameters, tracks, segments, theme, font, or references.
- Timing: negative/out-of-range frames, zero duration, start after end, or inconsistent segment/card timing.
- Composition: more than one simultaneous hero, presenter-safe-zone intrusion, unreadable type, insufficient hold, or excessive text.
- Determinism and export: arbitrary colors, true randomness, private animation clocks, missing assets/fonts, or incompatible transparency.

Blocking issues must be repaired. They cannot enter `lintOff`.

## Warnings and overrides

Warnings still require an attempted repair. Preserve one only when the intended visual meaning would otherwise be lost and the output remains readable and deterministic. Add `{ "code", "reason", "cardId" }` to `lintOff`, then rerun lint. The final report must contain zero blocking issues and must retain any warnings so a human can review them.
