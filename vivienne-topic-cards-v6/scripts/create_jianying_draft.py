from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

import pymediainfo
from pyJianYingDraft import (
    ClipSettings,
    DraftFolder,
    TextBorder,
    TextBackground,
    TextSegment,
    TextStyle,
    Timerange,
    TrackSpec,
    TrackType,
    VideoMaterial,
    VideoSegment,
)


@dataclass(frozen=True)
class MediaProbe:
    duration_us: int
    width: int
    height: int
    frame_rate: Fraction
    has_audio: bool


@dataclass(frozen=True)
class Caption:
    start_us: int
    end_us: int
    text: str


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def load_config(path: Path) -> dict[str, Any]:
    value = load_json(path)
    if not isinstance(value, dict):
        raise ValueError("Config must be a JSON object")
    required = {"draft_root", "draft_name", "source_video", "captions_json"}
    missing = sorted(required - value.keys())
    if missing:
        raise ValueError(f"Config is missing: {', '.join(missing)}")
    return value


def valid_draft_name(value: Any) -> str:
    name = str(value).strip()
    if not name or name in {".", ".."} or any(char in name for char in '<>:"/\\|?*'):
        raise ValueError("draft_name is not a valid Windows folder name")
    return name


def parse_rate(value: Any) -> Fraction:
    if value is None:
        raise ValueError("Video frame-rate metadata is missing")
    text = str(value).strip()
    return Fraction(text) if "/" in text else Fraction(text).limit_denominator(1001)


def probe_video(path: Path) -> MediaProbe:
    if not path.is_file():
        raise FileNotFoundError(path)
    if not pymediainfo.MediaInfo.can_parse():
        raise RuntimeError("pymediainfo cannot load the MediaInfo runtime")
    info = pymediainfo.MediaInfo.parse(
        str(path), mediainfo_options={"File_TestContinuousFileNames": "0"}
    )
    if not info.video_tracks:
        raise ValueError(f"No video track found: {path}")
    video = info.video_tracks[0]
    general = info.general_tracks[0] if info.general_tracks else None
    duration_ms = getattr(video, "duration", None)
    if duration_ms is None and general is not None:
        duration_ms = getattr(general, "duration", None)
    if duration_ms is None:
        raise ValueError("Video duration metadata is missing")
    rate: Any = getattr(video, "frame_rate", None)
    if getattr(video, "frame_rate_num", None) and getattr(video, "frame_rate_den", None):
        rate = f"{video.frame_rate_num}/{video.frame_rate_den}"
    return MediaProbe(
        duration_us=round(float(duration_ms) * 1000),
        width=int(video.width),
        height=int(video.height),
        frame_rate=parse_rate(rate),
        has_audio=bool(info.audio_tracks),
    )


def load_captions(path: Path, duration_us: int) -> list[Caption]:
    value = load_json(path)
    if not isinstance(value, list) or not value:
        raise ValueError("captions_json must contain a non-empty JSON array")
    captions: list[Caption] = []
    previous_end = 0
    for index, item in enumerate(value, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Caption {index} must be an object")
        try:
            start_us = round(float(item["start_ms"]) * 1000)
            end_us = round(float(item["end_ms"]) * 1000)
            text = str(item["text"]).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Caption {index} has invalid start_ms, end_ms, or text") from exc
        if start_us < 0 or end_us <= start_us:
            raise ValueError(f"Caption {index} has an invalid time range")
        if start_us < previous_end:
            raise ValueError(f"Caption {index} overlaps the previous caption")
        if end_us > duration_us + 100_000:
            raise ValueError(f"Caption {index} extends beyond the video duration")
        if not text:
            raise ValueError(f"Caption {index} is empty")
        end_us = min(end_us, duration_us)
        captions.append(Caption(start_us, end_us, text))
        previous_end = end_us
    return captions


def jianying_processes() -> list[dict[str, str]]:
    if os.name != "nt":
        return []
    result = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    matches: list[dict[str, str]] = []
    for row in csv.reader(result.stdout.splitlines()):
        if row and row[0].lower() in {"jianyingpro.exe", "capcut.exe"}:
            matches.append({"image": row[0], "pid": row[1] if len(row) > 1 else ""})
    return matches


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def color(config: dict[str, Any], key: str, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    value = config.get(key, fallback)
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError(f"{key} must contain three RGB values between 0 and 1")
    result = tuple(float(channel) for channel in value)
    if any(channel < 0 or channel > 1 for channel in result):
        raise ValueError(f"{key} must contain RGB values between 0 and 1")
    return result  # type: ignore[return-value]


def update_plaintext_meta(meta_path: Path, draft_dir: Path, draft_name: str, duration_us: int) -> None:
    meta = load_json(meta_path)
    if not isinstance(meta, dict):
        raise ValueError("draft_meta_info.json is not a JSON object")
    meta.update(
        {
            "draft_fold_path": str(draft_dir),
            "draft_id": str(uuid.uuid4()).upper(),
            "draft_name": draft_name,
            "draft_root_path": str(draft_dir.parent),
            "draft_type": "video",
            "tm_duration": duration_us,
            "tm_draft_modified": int(datetime.now(tz=timezone.utc).timestamp() * 1_000_000),
        }
    )
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def validate_draft(draft_dir: Path, expected_captions: int) -> dict[str, Any]:
    content = load_json(draft_dir / "draft_content.json")
    if not isinstance(content, dict):
        raise ValueError("draft_content.json is not a JSON object")
    tracks = content.get("tracks", [])
    summary: dict[str, int] = {}
    max_end = 0
    for track in tracks:
        track_type = str(track.get("type", "unknown"))
        segments = track.get("segments", [])
        summary[track_type] = summary.get(track_type, 0) + len(segments)
        for segment in segments:
            target = segment.get("target_timerange", {})
            max_end = max(max_end, int(target.get("start", 0)) + int(target.get("duration", 0)))
    media_paths = [
        item["path"]
        for item in content.get("materials", {}).get("videos", [])
        if item.get("path")
    ]
    missing_media = [path for path in media_paths if not Path(path).is_file()]
    declared_duration = int(content.get("duration", 0))
    structure_valid = (
        summary.get("video") == 1
        and summary.get("text") == expected_captions
        and not missing_media
        and max_end == declared_duration
    )
    return {
        "draft_dir": str(draft_dir),
        "track_summary": summary,
        "declared_duration_us": declared_duration,
        "calculated_timeline_end_us": max_end,
        "media_paths": media_paths,
        "missing_media_paths": missing_media,
        "structure_valid": structure_valid,
        "jianying_recognized": False,
        "visual_verified": False,
        "first_caption_verified": False,
        "final_caption_verified": False,
    }


def generate(config: dict[str, Any]) -> dict[str, Any]:
    running = jianying_processes()
    if running:
        raise RuntimeError(f"Jianying or CapCut is running; refusing to write: {running}")

    draft_root = Path(config["draft_root"]).expanduser().resolve()
    source = Path(config["source_video"]).expanduser().resolve()
    captions_path = Path(config["captions_json"]).expanduser().resolve()
    draft_name = valid_draft_name(config["draft_name"])
    if not draft_root.is_dir():
        raise FileNotFoundError(f"Draft root does not exist: {draft_root}")
    if not captions_path.is_file():
        raise FileNotFoundError(captions_path)
    draft_dir = draft_root / draft_name
    if draft_dir.exists():
        raise FileExistsError(f"Refusing to overwrite an existing draft: {draft_dir}")

    probe = probe_video(source)
    captions = load_captions(captions_path, probe.duration_us)
    foreground = color(config, "subtitle_color", (0.97, 0.99, 1.0))
    border_color = color(config, "subtitle_border_color", (0.01, 0.02, 0.04))

    manager = DraftFolder(str(draft_root))
    script = manager.create_draft(
        draft_name,
        probe.width,
        probe.height,
        round(float(probe.frame_rate)),
        allow_replace=False,
    )
    resources = draft_dir / "Resources"
    resources.mkdir(parents=True, exist_ok=False)
    video_copy = resources / f"remotion-render{source.suffix.lower()}"
    shutil.copy2(source, video_copy)

    video_track, subtitle_track = script.append_tracks(
        (
            TrackSpec(TrackType.video, str(config.get("video_track_name", "Remotion render"))),
            TrackSpec(TrackType.text, str(config.get("subtitle_track_name", "Editable captions"))),
        )
    )
    material = VideoMaterial(str(video_copy), material_name=source.stem)
    script.add_segment(
        VideoSegment(
            material,
            Timerange(0, probe.duration_us),
            source_timerange=Timerange(0, probe.duration_us),
        ),
        video_track,
    )

    text_style = TextStyle(
        size=float(config.get("subtitle_size", 7.2)),
        color=foreground,
        bold=bool(config.get("subtitle_bold", True)),
        align=1,
        auto_wrapping=True,
        max_line_width=float(config.get("subtitle_max_line_width", 0.78)),
    )
    border = TextBorder(color=border_color, width=float(config.get("subtitle_border_width", 34.0)))
    bg_config = config.get('subtitle_background')
    background = TextBackground(**bg_config) if bg_config else None
    position = ClipSettings(transform_y=float(config.get("subtitle_y", -0.73)))
    for caption in captions:
        script.add_segment(
            TextSegment(
                caption.text,
                Timerange(caption.start_us, caption.end_us - caption.start_us),
                style=text_style,
                border=border,
                background=background,
                clip_settings=position,
            ),
            subtitle_track,
        )

    script.save()
    update_plaintext_meta(
        draft_dir / "draft_meta_info.json", draft_dir, draft_name, probe.duration_us
    )
    report = validate_draft(draft_dir, len(captions))
    report.update(
        {
            "status": "generated-awaiting-jianying-verification",
            "source_sha256": sha256(source),
            "source_fps": str(probe.frame_rate),
            "source_has_audio": probe.has_audio,
            "caption_count": len(captions),
            "first_caption": captions[0].text,
            "final_caption": captions[-1].text,
        }
    )
    (draft_dir / "codex_validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a new Jianying draft from a Remotion render and reviewed captions"
    )
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = generate(load_config(args.config.resolve()))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(
            json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False, indent=2),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
