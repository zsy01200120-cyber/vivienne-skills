# OverlayProjectV1 contract

Read this before writing `overlay.json`. The authoritative runtime validator is `src/model/schema.ts`; if it differs, follow that file and update this reference.

## Root

```json
{
  "version": 1,
  "name": "项目名",
  "canvas": { "width": 1920, "height": 1080, "fps": 30 },
  "theme": "light",
  "skin": "vivi-fresh",
  "style": "editorial",
  "font": "PingFang SC",
  "segments": [],
  "tracks": [],
  "cards": [],
  "lintOff": []
}
```

`theme` is `light` or `dark`. `style` must be `editorial`, `minimal`, or `data`. `font` must be `PingFang SC` in the delivery build. Canvas width and height are fixed. A video is optional; when present it has `mediaRef`, `fit` (`cover` or `contain`), `muted`, and volume from 0 to 1.

## Timeline objects

- Segment: `id`, `label`, non-negative integer `startFrame`, positive integer `durationFrames`, and optional `dimAt` inside 0–`durationFrames`.
- Track: `id`, non-empty `label`, non-negative integer `order`, `visible`, and type `overlay`, `video`, or `audio`.
- Card: `id`, catalog `effectId`, existing `trackId`, optional existing `segmentId`, non-negative integer `startFrame`, positive integer `durationFrames`, non-negative integer `inOffset`, positive `playbackRate`, opacity 0–1, positive `scale`, finite `x`/`y`, integer `zIndex`, catalog-valid `params`, non-negative integer `seed`, and optional `label`.
- Lint override: `code`, non-empty reason (at least four trimmed characters for suppressible warnings), optional `cardId`, and optional `segmentId`. Errors cannot be suppressed.

Convert a timestamp to a frame with `round(seconds × fps)`. Do not infer subtitle timing from text length. Objects are strict: omit unsupported fields.
