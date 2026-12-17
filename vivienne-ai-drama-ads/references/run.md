# 运行说明与版本记录

## 安装

把完整的 `vivienne-ai-drama-ads` 目录放入 Codex 的 skills 目录，保留子目录结构。已有同名目录时先比对版本。新会话中用 `$vivienne-ai-drama-ads` 调用。脚本需 Python 3.9+，PATH 中有 FFmpeg 和 ffprobe，支持 libx264、AAC、libass、zoompan、ebur128、alimiter 和中文字体。测试使用 FFmpeg 6.0。无需 Python 第三方库。梦工厂需另行配置，包内无账号、媒体、模型或字体。

## 本地命令

以下从 Skill 根目录运行。把示例复制到独立工程，在工程里编辑。示例是虚构分镜，没有附素材。`plan` 可直接试跑。其余命令使用实际本地文件。

```sh
python3 -B -m unittest discover -s scripts -v
python3 -B scripts/drama.py plan assets/plan.json
python3 -B scripts/drama.py rhythm project/analysis/reference.mp4 --seconds 180
python3 -B scripts/drama.py check project/plan.json
python3 -B scripts/drama.py dry project/plan.json
python3 -B scripts/drama.py render project/plan.json --out project/cut-01
python3 -B scripts/drama.py qc project/cut-01/film.mp4
```

- `rhythm` 默认分析前 60 秒，可用整数参数 --seconds 指定 1 到 600 秒。根据片长覆盖完整故事，复核画面变化和低频起音。高速运动可能误报切镜，半拍与倍拍需要试听，空列表表示未找到稳定候选。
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

## 只换声音和按日交付

以下为两个独立操作。先在工程里将新句与保留的同期声、环境和配乐合成完整混音。输入须为已获准的本地文件。对于单独获准使用的参考声音，只取指定区间导出为独立声音素材，登记原始出处、范围与使用依据，不改名伪装来源。

```sh
python3 -B scripts/finish.py remux project/cut-01/film.mp4 project/mix.wav project/final-v2.mp4
python3 -B scripts/finish.py deliver project/final-v2.mp4 project/finished --timezone Asia/Shanghai
```

- remux 适用于单视频轨、单音轨 MP4 与同长的完整混音 WAV。音画差超过 40 毫秒、目标已存在或视频流哈希不同会拒绝输出。替换后完整解码。不会自动删旧对白或更新烧录字幕。需要改字幕时先修画面。
- deliver 只在已指定交付位置且已做视听复核后运行。传入已有的成片根目录，不传日期子目录。按运行当天的当地日期复制到 MMDD，默认北京时间。使用系统 IANA 时区数据。目标文件系统需支持硬链接以便无覆盖地提交临时副本。校验 SHA-256，相同文件可重复执行，不同内容的同名文件会被保护。不会移动原件、发送或发布。
- 检查原片与副本，回报实际路径、版本和未核实项。任务记录和素材留在私有工程。

## 1.1.0 验证与变化

- 补充了对标改编、定妆和分段提示词示例、角色原声参考、局部重剪与截尾方法。云端工具按宿主配置使用，本次打包没有发起付费任务。
- Python 3.9 和 FFmpeg 6.0 环境运行 11 项离线测试通过。新增合成素材实写 MP4、实帧分镜和末句字幕检查，验证第 61 秒切点、换声后视频流不变、时长不符拒绝、同日复用及同名冲突保护。
- 用本地长于一分钟的成片只读核对全程解码、黑场、响度及后半段切点。未随包附带真实素材。跨平台字体、角色相似度和具体作品的验收仍需在目标环境复核。

## 1.0.0 初版验证

- 七项回归测试覆盖时间轴与字幕、边界、对标改名副本、节拍与静音、音频探测、素材不足和滤镜链。合成输入使用 FFmpeg 测试图与正弦波，横竖版各输出 165 帧到空设备。
- 在已有本地成片上只读验证节奏分析、音画与黑场扫描，抽取三处实际画面验证临时 HTML 嵌图。未随包分发任何真实素材。
- 本轮没有调用云端生成或付费接口，没有新建成片。正式封装写盘、跨机器字体与最终主观效果仍需在有授权的实际项目中验证。
