#!/usr/bin/env python3
"""Offline, frame-based assembly for short narrative ads. No remote jobs."""
import argparse
import array
import base64
import hashlib
import html
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def require(test, reason):
    if not test:
        raise ValueError(reason)


def number(value, low, high):
    require(type(value) in (int, float) and low <= value <= high,
            f"数值超出 {low}..{high} 范围 {value!r}")
    return value


def integer(value, low, high):
    require(type(value) is int, f"需要整数 {value!r}")
    return number(value, low, high)


def local(path):
    path = path.resolve(strict=True)
    require(path.is_file() and path.suffix.lower() in {
        ".mp4", ".mov", ".mkv", ".webm", ".wav", ".mp3", ".m4a",
        ".aac", ".flac", ".png", ".jpg", ".jpeg", ".webp"
    }, f"需要本地媒体文件 {path.name}")
    return path


def probe(path):
    data = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        "-show_entries", "stream=codec_type,width,height,duration,avg_frame_rate,nb_frames:format=duration",
        "-of", "json", str(local(path))])
    return json.loads(data)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def srt_time(frame, fps):
    minutes, ms = divmod(round(frame * 1000 / fps), 60000)
    return f"{minutes//60:02}:{minutes%60:02}:{ms//1000:02},{ms%1000:03}"


def compile_plan(plan, root, check=True):
    fps = integer(plan["fps"], 12, 60)
    w, h = [integer(v, 128, 4096) for v in plan["size"]]
    require(w % 2 == h % 2 == 0, "宽高应为偶数")
    shots, tracks = plan["shots"], plan["audio"]
    require(shots and tracks, "需要镜头和独立声音轨")
    files, filters, rows, subs = [], [], [], []
    cache = {}

    def media(name):
        p = Path(name)
        require(name and not p.is_absolute() and ".." not in p.parts and ":" not in name,
                f"素材必须使用工程相对路径 {name}")
        p = (root / p).resolve()
        require(root in p.parents, "素材不能越过工程目录")
        return p

    blocked = {media(name) for name in plan["references"]}
    banned = {sha(local(p)) for p in blocked} if check else set()

    def attach(item, kind, stop):
        require(item["origin"] in ("generated", "licensed", "owned"), "缺少可用来源")
        p = media(item["file"])
        require(p not in blocked, "对标素材不可进片")
        if check:
            if p not in cache:
                require(sha(local(p)) not in banned, "检测到对标文件副本")
                cache[p] = probe(p)
            info = cache[p]
            stream = next((s for s in info["streams"] if s["codec_type"] == kind), None)
            require(stream, f"{p.name} 缺少 {kind} 流")
            if stop is not None:
                duration = float(stream.get("duration", info["format"].get("duration", 0)))
                require(stop <= duration + 0.001, f"{p.name} 素材时长不足")
        files.append(p)
        return len(files) - 1

    frame = 0
    for i, shot in enumerate(shots):
        frames = integer(shot["frames"], 1, fps * 600)
        require(shot["action"].strip(), "请描述画面动作")
        span = frames / fps
        fit = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
               f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
        if shot.get("poster", False):
            require(i == len(shots)-1 and Path(shot["file"]).suffix.lower() in
                    {".jpg", ".jpeg", ".png", ".webp"}, "末镜需要静态海报")
            src = attach(shot, "video", None)
            zoom = number(shot.get("zoom", 1.03), 1, 1.2)
            stage = (f"{fit},trim=end_frame=1,zoompan=z='1+({zoom}-1)*(1-on/{max(frames-1,1)})':"
                     f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={w}x{h}:fps={fps}")
        else:
            start = number(shot.get("in", 0), 0, 86400)
            take = number(shot.get("take", span), 0.001, 86400)
            src = attach(shot, "video", start + take)
            stage = (f"trim=start={start}:duration={take},setpts=(PTS-STARTPTS)*{span/take:.10f},"
                     f"fps={fps}:round=up,{fit},tpad=stop_mode=clone:stop_duration={span}")
        filters.append(f"[{src}:v:0]{stage},trim=end_frame={frames},format=yuv420p,"
                       f"setsar=1,settb=AVTB,setpts=N/({fps}*TB)[v{i}]")
        rows.append((frame, frame+frames, shot["action"]))
        frame += frames
    total = frame / fps
    require(total <= 600, "单次仅支持十分钟以内的短片")
    last = 0
    for n, (a, b, line) in enumerate(plan.get("captions", []), 1):
        integer(a, last, frame-1)
        integer(b, a+1, frame)
        require(line.strip() and not any(c in line for c in "{}<>\\\r\n"), "字幕请用单行纯文本")
        subs.append(f"{n}\n{srt_time(a,fps)} --> {srt_time(b,fps)}\n{line}\n\n")
        last = b
    subtitle = ",subtitles=lines.srt" if subs else ""
    filters.append("".join(f"[v{i}]" for i in range(len(shots))) +
                   f"concat=n={len(shots)}:v=1:a=0,settb=AVTB,setpts=N/({fps}*TB){subtitle}[outv]")
    for i, track in enumerate(tracks):
        offset = integer(track["at"], 0, frame-1)
        length = integer(track["frames"], 1, frame-offset)
        start = number(track.get("in", 0), 0, 86400)
        gain = number(track.get("db", 0), -80, 12)
        src = attach(track, "audio", start+length/fps)
        delay = round(offset*48000/fps)
        filters.append(f"[{src}:a:0]atrim=start={start}:duration={length/fps},asetpts=PTS-STARTPTS,"
                       f"aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,"
                       f"adelay={delay}S:all=1[a{i}]")
    filters.append("".join(f"[a{i}]" for i in range(len(tracks))) +
                   f"amix=inputs={len(tracks)}:normalize=0,apad,atrim=duration={total},"
                   "alimiter=limit=0.84:level=false:latency=true[outa]")
    return files, ";\n".join(filters), rows, "".join(subs)


def assemble(plan, root, dest=None):
    files, graph, rows, subs = compile_plan(plan, root)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/"lines.srt").write_text(subs, encoding="utf-8")
        (Path(tmp)/"graph.txt").write_text(graph, encoding="utf-8")
        args = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-xerror", "-filter_complex_threads", "2"]
        for path in files:
            args.extend(["-protocol_whitelist", "file", "-i", str(path)])
        args.extend(["-filter_complex_script", "graph.txt", "-map", "[outv]", "-map", "[outa]",
                     "-map_metadata", "-1", "-r", str(plan["fps"]), "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k"])
        if dest is None:
            args.extend(["-progress", "pipe:1", "-f", "null", "-"])
            progress = subprocess.check_output(args, cwd=tmp, text=True)
            count = int(re.findall(r"^frame=\s*(\d+)", progress, re.M)[-1])
            require(count == rows[-1][1], f"实际 {count} 帧与计划不符")
            print(f"空输出测试通过，共 {count} 帧")
        else:
            dest.mkdir(exist_ok=False)
            (dest/"lines.srt").write_text(subs, encoding="utf-8")
            subprocess.run(args+["-movflags", "+faststart", str(dest/"film.mp4")],
                           cwd=tmp, check=True)
            quality(dest/"film.mp4", plan, rows)
            board(dest, rows, plan["fps"])


def beat_candidates(samples):
    """Compare positive low-band energy changes in 10 ms windows."""
    power = [(sum(v*v for v in samples[i:i+80])/80)**0.2
             for i in range(0, len(samples)-79, 80)]
    changes = [max(b-a, 0) for a,b in zip(power, power[2:])]
    if len(changes) < 400:
        return []
    mean = sum(changes)/len(changes)
    x = [v-mean for v in changes]
    energy = sum(v*v for v in x)
    if energy < 1e-8:
        return []
    scores = {lag:sum(a*b for a,b in zip(x,x[lag:]))/energy for lag in range(29,103)}
    peaks = [n for n in range(30,102) if scores[n] > max(0.08,scores[n-1],scores[n+1])]
    return [round(6000/n,1) for n in sorted(peaks,key=scores.get,reverse=True)[:3]]


def rhythm(movie, seconds=60):
    integer(seconds, 1, 600)
    info = probe(movie)
    base = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-protocol_whitelist",
            "file", "-i", str(movie.resolve()), "-t", str(seconds)]
    scan = subprocess.run(base+["-an", "-vf", "scale=320:-2,select=gt(scene\\,0.32),showinfo",
                                "-f", "null", "-"], stderr=subprocess.PIPE,
                          check=True, text=True).stderr
    cuts = [round(float(t),3) for t in re.findall(r"pts_time:\s*([0-9.e+-]+)",scan)
            if float(t) <= seconds]
    tempo = []
    if any(s["codec_type"] == "audio" for s in info["streams"]):
        pcm = subprocess.check_output(base+["-v", "error", "-vn", "-af", "lowpass=f=160",
                                           "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
        samples = array.array("h", pcm)
        if sys.byteorder != "little":
            samples.byteswap()
        tempo = beat_candidates(samples)
    print(json.dumps({"cut_candidates_s":cuts, "bpm_candidates":tempo}))


def quality(movie, plan=None, rows=None):
    meta = probe(movie)
    streams = {s["codec_type"]:s for s in meta["streams"]}
    video, audio = streams["video"], streams["audio"]
    seconds = float(video["duration"])
    require(abs(seconds-float(audio["duration"])) <= 0.08, "音画时长偏差超过 80ms")
    if plan:
        require([video["width"], video["height"]] == plan["size"], "尺寸不符")
        require(int(video["nb_frames"]) == rows[-1][1], "帧数不符")
        require(abs(seconds-rows[-1][1]/plan["fps"]) < 0.01, "片长不符")
    scan = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
        "-protocol_whitelist", "file", "-i", str(movie.resolve()), "-vf", "blackdetect=d=0.06",
        "-af", "ebur128=peak=true", "-f", "null", "-"], check=True, stderr=subprocess.PIPE,
        text=True).stderr
    blacks = re.findall(r"black_start:[^\n]+", scan)
    summary = scan.rsplit("Summary:", 1)[-1]
    loudness = re.findall(r"I:\s+([-\d.inf]+) LUFS", summary)
    peak = re.findall(r"Peak:\s+([-\d.inf]+) dBFS", summary)
    require(peak and loudness and math.isfinite(float(peak[-1])), "请检查声音是否全静音或计量失败")
    print(json.dumps({"seconds":seconds, "size":[video["width"],video["height"]],
                      "LUFS":loudness[-1], "true_peak_dB":peak[-1], "black_review":blacks,
                      "peak_review":float(peak[-1]) > -1}, ensure_ascii=False))


def board(dest, rows, fps):
    parts = ['<!doctype html><meta charset="utf-8"><title>实帧分镜</title>',
             '<style>body{max-width:860px;margin:auto;font:18px/1.6 sans-serif}'
             'video{width:100%}img{width:36%;vertical-align:middle;margin-right:20px}</style>',
             '<video controls src="film.mp4"></video>']
    for i, (a, b, action) in enumerate(rows, 1):
        jpg = subprocess.check_output(["ffmpeg", "-v", "error", "-nostdin",
            "-protocol_whitelist", "file", "-ss", str(((a+b-1)//2)/fps), "-i",
            str(dest/"film.mp4"), "-frames:v", "1", "-vf", "scale=480:-2",
            "-c:v", "mjpeg", "-f", "image2pipe", "-"])
        require(jpg.startswith(b"\xff\xd8"), f"镜头 {i} 抽帧失败")
        data = base64.b64encode(jpg).decode()
        parts.append(f'<p><img alt="{i}" src="data:image/jpeg;base64,{data}">'
                     f'{i:02} · {a/fps:.2f}–{b/fps:.2f}s　{html.escape(action)}</p>')
    (dest/"board.html").write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "check", "dry", "render", "qc", "rhythm"])
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--seconds", type=int, help="rhythm 分析时长，默认 60 秒，最多 600 秒")
    args = parser.parse_args()
    if args.seconds is not None and args.mode != "rhythm":
        parser.error("--seconds 仅用于 rhythm")
    source = args.source.resolve(strict=True)
    if args.mode == "rhythm":
        return rhythm(source, 60 if args.seconds is None else args.seconds)
    if args.mode == "qc":
        return quality(source)
    plan = json.loads(source.read_text(encoding="utf-8"))
    if args.mode in ("plan", "check"):
        _, _, rows, _ = compile_plan(plan, source.parent, args.mode == "check")
        print(f"{len(rows)} 镜 · {rows[-1][1]} 帧 · {rows[-1][1]/plan['fps']:.3f} 秒")
    elif args.mode == "dry":
        assemble(plan, source.parent)
    else:
        require(args.out and not args.out.is_symlink(), "render 需要 --out 新目录")
        assemble(plan, source.parent, args.out.resolve())


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
        sys.exit(f"停止，检查素材或参数 → {error}")
