---
name: vivienne-talking-head
description: Vivienne 口播剪辑，本地转写、删停顿和重录、字幕、FFmpeg预览与成片。用于现有真人口播素材；无需语音识别 API Key。维护者 Vivienne。
metadata:
  version: "0.1.0"
---

# Vivienne 口播剪辑 · Vivienne 维护

基于 Browser Use 的 Video Use（MIT）衍生，保留 LICENSE；本版新增本地 faster-whisper 转写入口。不是剪映原生草稿生成器。默认处理用户原片，不改变原文件，不自动套用其他项目风格。

## 先检查实际环境

读取 [安装与本地转写](INSTALL.md)，优先复用已装依赖和本地模型。不要因为没有 API Key 就判定不能剪辑。不要把别人电脑的绝对路径、虚拟环境或密钥打包进去。

“免费”指本地语音识别不收 API 调用费，不代表 AI 助手订阅、电脑、电力或付费素材免费。首次安装依赖和下载模型需要网络，之后使用缓存模型离线转写，视频不上传。缺模型时明确提示，不能静默转用云服务。

## 剪辑流程

1. ffprobe 核对时长、实际方向、帧率和声音；抽帧了解人物及字幕安全区。
2. 运行 `helpers/transcribe.py 原片 --edit-dir 本期工程`，再运行 `helpers/pack_transcripts.py --edit-dir 本期工程`。输出包含词级时间戳。读取全文；重录、数字、否定和专有名词用短窗口音频复核。Whisper 可能漏掉重复、轻声或编造静音段，不能仅按转写自动删话。
3. 沿用用户已确认的剪辑范围。普通口播默认保留画幅与自然语速，删明显重录和长停顿、加清晰字幕；新需求不明时只问影响结果的缺项。
4. 写 edl.json：`sources` 为源ID到绝对路径的映射；`ranges` 每项含 source/start/end/quote/reason；可选 grade、overlays、subtitles。按词和完整短语边界切，边缘留30–200ms并复听，不能删半字。保留否定、条件与完整结尾。
5. 用 `helpers/render.py edl.json -o preview.mp4 --preview` 出预览。每段提取后无损拼接；切口30ms淡入淡出。叠加动效时PTS移到对应输出位置；字幕在最后一层。master.srt 时间为 `源词时间 - 源段起点 + 输出段累计时间`。字幕按中文短语分行，选本机可用中文字体；不要直接沿用渲染器的英文两词大写自动字幕。该辅助渲染器支持外部SRT，按实际画面调整其字幕样式常量的项目副本，不改已安装Skill。
6. 检查每个切口前后、开头、结尾和中间画面；复核字幕和声音，ffprobe检查时长与EDL一致。无法试听或原生预览时逐项说明，不声称全部验收。修订另存版本。
7. 交付预览、SRT、EDL和检查记录；沿用用户导出授权，无授权时先交预览。所有素材和产物放在用户指定工程或原片旁edit目录，不写入Skill。原始文件保留。

## 随包工具

- `helpers/transcribe.py`：本地CPU/int8词时间戳，内容哈希校验缓存，默认不联网。
- `helpers/pack_transcripts.py`：词时间戳合并为可读短语，停顿仍可定位。
- `helpers/render.py`：按EDL分段、调色、拼接、叠层、字幕最后处理。用 `--help` 查看当前参数。
- `helpers/grade.py`、`helpers/timeline_view.py`：调色和切口检查辅助。安装依赖见 INSTALL.md。

缓存JSON文件名带源路径摘要；EDL的sources ID以及自动字幕查找必须与JSON文件stem一致，或自行生成并显式指定master.srt。历史缓存不混入当前transcripts目录。

本版无多人说话者分离，不把推测的说话者当识别结果。CPU速度取决于硬件；small模型只是默认速度/准确率折中，不保证所有中文正确。修改转写后需复核切点，不能用静音阈值替代语义判断。
