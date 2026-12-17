#!/usr/bin/env python3
"""Local MP4 audio replacement and verified date-based delivery."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

from drama import local, probe, quality, require, sha


def video_hash(path):
    return subprocess.check_output([
        "ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file",
        "-i", str(path), "-map", "0:v:0", "-c:v", "copy",
        "-f", "hash", "-hash", "sha256", "-"
    ]).strip()


def publish(src, dst):
    """Publish only a complete file. A concurrent delivery cannot be overwritten."""
    try:
        os.link(src, dst)
    except FileExistsError:
        require(not dst.is_symlink() and dst.is_file() and sha(dst) == sha(src),
                "目标已存在且与本次内容不同，请另取版本名")
    require(sha(dst) == sha(src), "目标副本校验失败")
    return dst


def mp4(path):
    path = local(path)
    require(path.suffix.lower() == ".mp4", "需要 MP4 成片")
    streams = probe(path)["streams"]
    require(sorted(s["codec_type"] for s in streams) == ["audio", "video"],
            "只支持单视频轨和单音轨的成片，额外轨道请单独处理")
    return path


def remux(movie, mix, out):
    movie = mp4(movie)
    mix = local(mix)
    require(out.suffix.lower() == ".mp4" and not out.exists() and not out.is_symlink(),
            "请指定不存在的 MP4 输出文件")
    tracks = probe(mix)["streams"]
    require(len(tracks) == 1 and tracks[0]["codec_type"] == "audio",
            "输入应为完整混音单音轨文件")
    v = next(x for x in probe(movie)["streams"] if x["codec_type"] == "video")
    require(abs(float(v["duration"]) - float(tracks[0]["duration"])) <= .04,
            "整轨混音与画面相差超过 40ms，请先对齐")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        result = Path(tmp)/"mux.mp4"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
            "-protocol_whitelist", "file", "-i", str(movie),
            "-protocol_whitelist", "file", "-i", str(mix),
            "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(result)
        ], check=True)
        quality(result)
        require(video_hash(movie) == video_hash(result), "视频流发生变化")
        return publish(result, out.absolute())


def deliver(movie, root, timezone="Asia/Shanghai"):
    movie = mp4(movie)
    root = root.resolve(strict=True)
    require(root.is_dir(), "请指定已确认的现有成片根目录")
    quality(movie)
    folder = root / datetime.now(ZoneInfo(timezone)).strftime("%m%d")
    require(not folder.is_symlink(), "日期目录不能是符号链接")
    folder.mkdir(exist_ok=True)
    dst = folder/movie.name
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp)/"verified.mp4"
        shutil.copyfile(movie, stage)
        require(sha(stage) == sha(movie), "复制期间文件发生变化")
        return publish(stage, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    audio = modes.add_parser("remux", help="只替换整片混音，保持视频流")
    audio.add_argument("movie", type=Path)
    audio.add_argument("mix", type=Path)
    audio.add_argument("out", type=Path)
    delivery = modes.add_parser("deliver", help="按交付日期复制并核对 SHA-256")
    delivery.add_argument("movie", type=Path)
    delivery.add_argument("root", type=Path)
    delivery.add_argument("--timezone", default="Asia/Shanghai")
    args = parser.parse_args()
    if args.mode == "remux":
        print(remux(args.movie, args.mix, args.out))
    else:
        print(deliver(args.movie, args.root, args.timezone))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"停止，请核对文件与参数 → {exc}")
