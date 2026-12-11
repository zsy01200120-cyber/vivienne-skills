---
name: remotion-jianying-packager
description: Package local talking-head videos with content-driven Remotion motion graphics, then save a new Jianying Pro draft with editable subtitles. Use for purple-black and cyan data-frame styling, similar technology-style talking-head packaging, or requests that combine Remotion effects with Jianying draft delivery. Do not use for ChatCut projects or subtitle-only edits that do not need Remotion styling.
---

# Remotion Jianying Packager

Turn a local speech-led video into a reviewed Remotion render and a new editable Jianying draft. Preserve the source audio in the Remotion render and keep captions as separate Jianying text segments.

## Workflow

1. Inspect the source media and transcribe it. For transcription and repair, read [references/caption-review.md](references/caption-review.md).
2. When the user asks to review a storyboard first, stop after presenting a time-coded storyboard. Continue production after their approval or subsequent instruction.
3. Build motion graphics from the current transcript. Read [references/tech-packaging.md](references/tech-packaging.md) for the visual system. Copy or adapt [assets/remotion-tech-frame/TechFrame.tsx](assets/remotion-tech-frame/TechFrame.tsx) and [assets/remotion-tech-frame/theme.ts](assets/remotion-tech-frame/theme.ts) rather than recreating the frame.
4. Render representative stills from the hook, body, transition, and ending. Inspect them for legibility, face and hand occlusion, subtitle clearance, and visual continuity before rendering the full video.
5. Render the full composition with the original speech audio. Verify duration, dimensions, audio presence, and the first and final seconds.
6. Review the caption JSON, then read [references/jianying-draft.md](references/jianying-draft.md) and run [scripts/create_jianying_draft.py](scripts/create_jianying_draft.py) to create a new draft.
7. Open Jianying, select the new draft, and verify that the video loads and the first and final caption segments are present and editable.

## Constraints

- Derive scene wording, numbers, and timing from the current transcript. Do not reuse prior project copy.
- Do not package or copy user media, rendered output, transcripts, or user-specific paths into this skill.
- Never overwrite an existing Jianying draft.
- Do not write a draft while Jianying or CapCut is running. Close it first, create the draft, then reopen it for verification.
- Treat the baked Remotion render as one video track and Jianying captions as a separate editable text track.
- Keep changes within the requested project. Creating this skill does not authorize publishing, uploading, or replacing a source file.
