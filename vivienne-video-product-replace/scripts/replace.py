#!/usr/bin/env python3
"""Replace a visible product with an approved transparent PNG in a CFR MP4."""
import argparse
import json
import math
import shutil
import subprocess as sp
import tempfile
from fractions import Fraction
from pathlib import Path

FF = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n"]


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def local(root, name, suffix):
    path = (root/name).resolve(strict=True)
    need(path.is_file() and path.suffix.lower() == suffix, f"需要本地 {suffix} 文件")
    return path


def probe(path, frames=False):
    args = ["ffprobe", "-v", "error", "-protocol_whitelist", "file"]
    if frames:
        args += ["-select_streams", "v:0", "-show_frames", "-show_entries",
                 "frame=best_effort_timestamp_time,key_frame"]
    else:
        args += ["-show_streams"]
    return json.loads(sp.check_output(args+["-of", "json", str(path)]))


def info(path):
    streams = probe(path)["streams"]
    vs = [s for s in streams if s["codec_type"] == "video"]
    need(len(vs) == 1 and all(s["codec_type"] in ("video","audio") for s in streams),
         "只接收单视频流、零或多条音轨，其他流请先单独保护")
    v = vs[0]
    w, h = v["width"], v["height"]
    need(w % 2 == h % 2 == 0 and max(w,h) <= 4096 and v["pix_fmt"] == "yuv420p"
         and v.get("color_range") != "pc" and v.get("color_space","bt709") == "bt709"
         and v.get("color_transfer","bt709") in ("bt709","unknown")
         and v.get("sample_aspect_ratio","1:1") in ("1:1","N/A")
         and not any(x.get("rotation") for x in v.get("side_data_list",[])),
         "需偶数尺寸、无旋转、方形像素、8 位 SDR BT.709 限幅 yuv420p")
    fps = Fraction(v["avg_frame_rate"])
    need(0 < fps <= 120 and float(v.get("start_time",0)) == 0, "帧率或起始时间异常")
    frames = probe(path, True)["frames"]
    need(frames and all(abs(float(f["best_effort_timestamp_time"])-i/float(fps)) < .001
                       for i,f in enumerate(frames)), "非恒帧率或时间戳不连续")
    return v, fps, [i for i,f in enumerate(frames) if f["key_frame"]], len(frames)


def integer(n, a, b):
    need(type(n) is int and a <= n <= b, f"整数 {n} 超出 {a}..{b}")
    return n


def real(n, a, b):
    need(type(n) in (int,float) and math.isfinite(n) and a <= n <= b, "参数超出范围")
    return n


def params(p, W, H, count, offset):
    need(not p.keys()-{"source","product","frames","size","keys","light","shade",
                       "shadow","protect","blur"}, "未知字段，请核对示例")
    first, end = p["frames"]
    integer(first,0,count-1)
    integer(end,first+1,count)
    w,h = [integer(i, 2, 4096) for i in p["size"]]
    keys, zones = p["keys"], p.get("protect",[])
    need(keys and keys[0][0] == first, "首个关键帧须等于替换起点")
    prev = first-1
    for n,x,y,g in keys:
        prev = integer(n,prev+1,end-1)
        integer(x,1-w,W-1)
        integer(y,1-h,H-1)
        real(g,0,2)
    dx,dy,opacity = p.get("shadow",[0,0,0])
    integer(dx,-w,w)
    integer(dy,-h,h)
    real(opacity,0,1)
    shade = real(p.get("shade",0),0,1)
    def rect(x,y,rw,rh):
        integer(x,0,W-1)
        integer(y,0,H-1)
        integer(rw,1,W-x)
        integer(rh,1,H-y)
    light = p.get("light",[0,0,1,1,0])
    x,y,rw,rh,ref = light
    rect(x,y,rw,rh)
    real(ref,0,219)
    for a,b,x,y,rw,rh,lo,hi in zones:
        integer(a,first,end-1)
        integer(b,a+1,end)
        rect(x,y,rw,rh)
        integer(lo,0,254)
        integer(hi,0,255)
        need(hi > lo or (lo == hi == 0), "遮挡阈值异常")
    values = [[W,H,w,h,first,end,offset,count,dx,dy,opacity,shade],
              [*light,len(keys),len(zones)],*keys,*zones]
    return "\n".join(" ".join(map(str,row)) for row in values)


def hashes(path, audio=False):
    flags = (["-map","0:a?", "-c","copy","-f","streamhash"] if audio
             else ["-map","0:v:0","-fps_mode","passthrough","-f","framemd5"])
    out = sp.check_output(FF+["-protocol_whitelist","file","-i",str(path)]+flags+["-"],
                          text=True)
    return [s.split(",")[-1].strip() for s in out.splitlines() if not s.startswith("#")]


def run(plan, dest):
    plan = plan.resolve(strict=True)
    p = json.loads(plan.read_text(encoding="utf-8"))
    src = local(plan.parent,p["source"],".mp4")
    png = local(plan.parent,p["product"],".png")
    v,fps,keys,total = info(src)
    W,H = v["width"],v["height"]
    params(p,W,H,total,0)
    start,end = p["frames"]
    # Only reuse the prefix when the stream can restart at the exact edit boundary.
    off = start if (start in keys and v["codec_name"] == "h264" and
                    v.get("has_b_frames") == 2 and fps.denominator == 1) else 0
    need(probe(png)["streams"][0]["pix_fmt"] in ("rgba","bgra","rgba64be","rgba64le"),
         "请提供带透明通道的 RGBA PNG")
    w,h = p["size"]
    blur = real(p.get("blur",0.7),0,10)
    need(not dest.exists() and not dest.is_symlink(), "目标已存在，换一个新目录")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        wd = Path(tmp)
        def ff(*args):
            sp.run(FF+list(map(str,args)), cwd=wd, check=True)
        sp.run(["c++","-std=c++17","-O3",str(Path(__file__).resolve().with_name("composite.cpp")),
                "-o","composite"],cwd=wd,check=True)
        (wd/"params").write_text(params(p,W,H,total,off))
        filters = f"scale={w}:{h}:flags=lanczos:out_color_matrix=bt709,format=yuva444p"
        if blur:
            filters += f",gblur=sigma={blur}"
        ff("-protocol_whitelist","file","-i",png,"-vf",filters,"-frames:v",1,"-f","rawvideo","layer")
        alpha = (wd/"layer").read_bytes()[3*w*h:]
        need(len(alpha)==w*h and min(alpha)<128 and max(alpha)>128, "产品图缺少透明背景或可见主体")
        dec = FF+["-protocol_whitelist","file","-i",str(src),"-an","-vf",f"trim=start_frame={off}",
                  "-fps_mode","passthrough","-pix_fmt","yuv420p","-f","rawvideo","-"]
        enc = FF+["-f","rawvideo","-pix_fmt","yuv420p","-video_size",f"{W}x{H}",
                  "-framerate",str(fps),"-i","-","-c:v","libx264","-preset","fast",
                  "-crf","14","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
                  "-video_track_timescale",v["time_base"].split("/")[-1],
                  "-x264-params","repeat-headers=1","edit.mp4"]
        with sp.Popen(dec,cwd=wd,stdout=sp.PIPE) as reader:
            with sp.Popen(["./composite"],cwd=wd,stdin=reader.stdout,stdout=sp.PIPE) as mixer:
                reader.stdout.close()
                sp.run(enc,cwd=wd,stdin=mixer.stdout,check=True)
                mixer.stdout.close()
                need(mixer.wait()==0 and reader.wait()==0, "视频处理失败")
        source = ["-i","edit.mp4"]
        if off:
            ff("-i",src,"-map","0:v:0","-frames:v",off,"-c","copy","prefix.mp4")
            (wd/"join").write_text(f"ffconcat version 1.0\nfile prefix.mp4\nduration {off/float(fps):.6f}\nfile edit.mp4\n")
            source = ["-f","concat","-safe","1","-i","join"]
        ff(*source,"-i",src,"-map","0:v:0","-map","1:a?","-c","copy",
           "-map_metadata","-1","-movflags","+faststart","result.mp4")
        output = wd/"result.mp4"
        final,fps2,_,count = info(output)
        need((final["width"],final["height"],count,fps2)==(W,H,total,fps), "输出规格不符")
        tracks = [s for s in probe(src)["streams"] if s["codec_type"]=="audio"]
        if tracks:
            need(hashes(src,True)==hashes(output,True), "音轨校验失败")
            after = [s for s in probe(output)["streams"] if s["codec_type"]=="audio"]
            need(all(abs(float(a.get("start_time",0))-float(b.get("start_time",0)))<.002
                     for a,b in zip(tracks,after)), "音轨起点变化")
        if off:
            need(hashes(src)[:off]==hashes(output)[:off], "前段逐帧校验失败")
        report = {"frames":total,"fps":str(fps),"edit":[start,end],"audio_streams_verified":len(tracks),
                  "prefix_frames_verified":off,"encoded_range":[off,total],"visual_review":"pending"}
        dest.mkdir()
        shutil.move(str(output),dest/"result.mp4")
        (dest/"checks.json").write_text(json.dumps(report,indent=2))
        print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    run(args.plan,args.out)
