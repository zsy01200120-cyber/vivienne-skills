# Jianying Draft Delivery

Use `scripts/create_jianying_draft.py` after the Remotion render and captions have been reviewed.

## Preconditions

- The rendered video has passed visual and audio checks.
- The caption JSON follows `caption-review.md` and has been reviewed.
- Jianying Pro and CapCut are closed.
- The requested draft name does not already exist under the draft root.
- Python has `pyJianYingDraft==0.3.0` and `pymediainfo`; MediaInfo must be available to `pymediainfo`.

Create a UTF-8 configuration file:

```json
{
  "draft_root": "C:/Users/USER/AppData/Local/JianyingPro/User Data/Projects/com.lveditor.draft",
  "draft_name": "Project_科技包装_01",
  "source_video": "C:/path/to/remotion-render.mp4",
  "captions_json": "C:/path/to/captions.json",
  "video_track_name": "Remotion科技动效成片",
  "subtitle_track_name": "可编辑字幕",
  "subtitle_size": 7.2,
  "subtitle_y": -0.73,
  "subtitle_max_line_width": 0.78
}
```

Run:

```powershell
python scripts/create_jianying_draft.py --config C:\path\to\config.json
```

The script copies the render into the new draft's `Resources` folder, creates one video track and one editable text track, and writes `codex_validation.json`. It refuses to write if Jianying is running or the target draft already exists.

After generation, launch Jianying, open the named draft, and verify the canvas, audio, duration, and editable first and final captions. The JSON structural report does not replace this live check because Jianying versions can change draft compatibility.
