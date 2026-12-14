# 运行说明与版本记录

## 安装

把完整的 `vivienne-ai-drama-ads` 目录放入 Codex 的 skills 目录，保留子目录结构。已有同名目录时先比对版本。新会话中用 `$vivienne-ai-drama-ads` 调用。脚本需 Python 3.9+，PATH 中有 FFmpeg 和 ffprobe，支持 libx264、AAC、libass、zoompan、ebur128、alimiter 和中文字体。测试使用 FFmpeg 6.0。无需 Python 第三方库。梦工厂需另行配置，包内无账号、媒体、模型或字体。

## 本地命令

以下从 Skill 根目录运行。把示例复制到独立工程，在工程里编辑。示例是虚构分镜，没有附素材。`plan` 可直接试跑。其余命令使用实际本地文件。

```sh
python3 -B scripts/test_drama.py
python3 -B scripts/drama.py plan assets/plan.json
python3 -B scripts/drama.py rhythm project/analysis/reference.mp4
python3 -B scripts/drama.py check project/plan.json
python3 -B scripts/drama.py dry project/plan.json
python3 -B scripts/drama.py render project/plan.json --out project/cut-01
python3 -B scripts/drama.py qc project/cut-01/film.mp4
```

- `rhythm` 分析前 60 秒的画面变化和低频起音。高速运动可能误报切镜，半拍与倍拍需要试听，空列表表示未找到稳定候选。
- `plan` 检查时序和字段，不读取媒体。`check` 再查来源、文件哈希、音视频流和可用时长。`dry` 实际解码并执行滤镜和编码，输出丢弃，检查总帧数。运行前确认有本地处理授权。
- `render` 只写入新的输出子目录，父目录须已存在。生成烧录字幕的 `film.mp4`、独立 `lines.srt` 和取每镜中间帧的 `board.html`。已有目录会拒绝覆盖。失败时保留部分产物供排错，勿当作交付完成。打包时将 HTML 与 MP4 放在一起。原工程中的时间表、素材与来源记录要保留。
- `qc` 检查本地视频的音画时长差、解码、黑场、综合响度与真峰值。`render` 还核对计划尺寸、帧数和片长。黑场与高峰值标记需要复看。字幕位置、发音、混音和人物一致性需人工验收。

## 时间表字段

所有文件相对 `plan.json`，只用受信任的本地普通媒体。对标仅登记在 `references` 数组，原创项目填空数组。每条素材 `origin` 仅填 `generated`、`licensed`、`owned` 中有依据的一项。声明不会自动核实许可，也无法识别转码、裁切或截取的对标素材。

| 字段 | 用法 |
| --- | --- |
| fps / size | 整数帧率和偶数宽高。按源素材确定，画面等比适配，留边时人工检查。 |
| shots | 按顺序拼接，每镜有 file、origin、frames、action。in 为源入点秒数，take 为截取秒数，等速映射到 frames 帧。省略 take 表示原速。镜头原声默认全部静音。 |
| poster | 末镜静态图设为 true，zoom 控制起始放大倍数，最后回到 1。填 1 保持静态。 |
| audio | 独立声音条目。at 是时间线起始帧，frames 是占用帧数，in 是源入点秒数，db 是增益。用独立条目保留获准的同期声，可指定同一视频为来源。镜头变速时需另行对齐声音。 |
| captions | 每条为起始帧、结束帧和单行纯文本组成的数组，左闭右开，不重叠。需检查系统字体和换行。 |

示例中首镜截取 1.8 秒，放进 30 fps 的 42 帧，得到约 1.29 倍速。换镜时若要保持其余同步，优先保持 frames，仅改 file、in 和 take。需要整体缩短时按累计帧差同步移动后续配音和字幕。

## 1.0.0 初版验证

- 七项回归测试覆盖时间轴与字幕、边界、对标改名副本、节拍与静音、音频探测、素材不足和滤镜链。合成输入使用 FFmpeg 测试图与正弦波，横竖版各输出 165 帧到空设备。
- 在已有本地成片上只读验证节奏分析、音画与黑场扫描，抽取三处实际画面验证临时 HTML 嵌图。未随包分发任何真实素材。
- 本轮没有调用云端生成或付费接口，没有新建成片。正式封装写盘、跨机器字体与最终主观效果仍需在有授权的实际项目中验证。
