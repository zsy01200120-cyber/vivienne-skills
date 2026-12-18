#!/usr/bin/env python3
"""Offline revision tools. Times for a line refer to the untrimmed master."""
import argparse
from array import array
from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from drama import compile_plan, integer, local, number, probe, require
from finish import publish

RATE = 48000


def trim_plan(original, root, count):
    """Keep track offsets and caption boundaries on the same frame clock."""
    compile_plan(original, root, check=False)
    plan = deepcopy(original)
    fps = plan["fps"]
    integer(count, 1, sum(x["frames"] for x in plan["shots"])-1)
    left = count
    while left >= plan["shots"][0]["frames"]:
        left -= plan["shots"].pop(0)["frames"]
    first = plan["shots"][0]
    if left:
        require(not first.get("poster"), "请在原工程调整动态海报的起点")
        length = first["frames"]
        take = first.get("take", length/fps)
        first["in"] = first.get("in", 0) + take*left/length
        first["take"] = take*(length-left)/length
        first["frames"] -= left
    tracks = []
    for item in plan["audio"]:
        lost = max(0, count-item["at"])
        if lost >= item["frames"]:
            continue
        if lost:
            item["in"] = item.get("in", 0) + lost/fps
            item["frames"] -= lost
        item["at"] = max(0, item["at"]-count)
        tracks.append(item)
    plan["audio"] = tracks
    plan["captions"] = [[max(0, a-count), b-count, line]
                        for a, b, line in plan.get("captions", []) if b > count]
    compile_plan(plan, root, check=False)
    return plan


def decode(path, window=None):
    path = local(path)
    streams = [s for s in probe(path)["streams"] if s["codec_type"] == "audio"]
    require(len(streams) == 1, "输入需要唯一音轨")
    filters = "aresample=48000,aformat=channel_layouts=stereo"
    if window:
        filters += f",atrim=start_sample={window[0]}:end_sample={window[1]}"
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
        "-i", str(path), "-map", "0:a:0", "-af", filters, "-t", "601",
        "-f", "f32le", "-"])
    data = array("f")
    data.frombytes(raw)
    if sys.byteorder != "little":
        data.byteswap()
    require(0 < len(data) <= RATE*2*600, "音轨为空或超过十分钟")
    return data


def patch(mix, bed, line, output, start, end, gain=0, fade_ms=8):
    """Crossfade into bed + pickup, never add a second voice over the old line."""
    output = output.absolute()
    require(output.suffix.lower() == ".wav" and not output.exists()
            and not output.is_symlink(), "请指定未占用的 WAV 路径")
    require(len({local(p) for p in (mix, bed, line)}) == 3, "请分别提供原混音、无对白底轨和新句")
    a, b = [round(number(v, 0, 600)*RATE) for v in (start, end)]
    fade = round(number(fade_ms, 1, 100)*RATE/1000)
    gain = 10**(number(gain, -60, 18)/20)
    require(b-a > 2*fade, "替换区间不足以容纳淡化")
    base = decode(mix)
    require(2*b <= len(base), "替换区间超出混音")
    floor = decode(bed, (a, b))
    voice = decode(line)
    require(len(floor) == 2*(b-a), "无对白底轨未覆盖替换区间")
    require(len(voice) == len(floor), f"新句须对齐至 {b-a} 个采样帧，实际 {len(voice)//2}")
    require(max(map(abs, voice)) > 1e-5, "补录音轨无声")
    for i, sample in enumerate(voice):
        pos = i//2
        weight = min(1, pos/fade, (b-a-1-pos)/fade)
        j = 2*a+i
        base[j] += weight*(floor[i] + gain*sample - base[j])
        require(math.isfinite(base[j]) and abs(base[j]) < 1, "替换区间削波，请调整增益")
    if sys.byteorder != "little":
        base.byteswap()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"mix.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-n", "-f", "f32le",
                        "-ar", str(RATE), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le",
                        str(stage)], input=base.tobytes(), check=True)
        return publish(stage, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    head = modes.add_parser("head", help="从时间表开头删去指定帧数")
    head.add_argument("plan", type=Path)
    head.add_argument("out", type=Path)
    head.add_argument("--frames", type=int, required=True)
    line = modes.add_parser("line", help="用无对白底轨和新句替换原混音中的一句")
    for key in ("mix", "bed", "take", "out"):
        line.add_argument(key, type=Path)
    for key in ("start", "end"):
        line.add_argument("--"+key, type=float, required=True)
    line.add_argument("--gain", type=float, default=0)
    line.add_argument("--fade-ms", type=float, default=8)
    args = parser.parse_args()
    if args.mode == "head":
        root = args.plan.resolve(strict=True).parent
        require(args.out.parent.resolve() == root and args.out.suffix.lower() == ".json",
                "新时间表须与原表同目录且为 JSON")
        plan = trim_plan(json.loads(args.plan.read_text(encoding="utf-8")), root, args.frames)
        with args.out.open("x", encoding="utf-8") as f:
            f.write(json.dumps(plan, ensure_ascii=False, indent=2)+"\n")
    else:
        patch(args.mix, args.bed, args.take, args.out, args.start, args.end,
              args.gain, args.fade_ms)
    print(args.out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"请核对修订参数与文件 → {exc}")
