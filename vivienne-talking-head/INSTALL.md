# 安装与本地转写

解压整个 vivienne-talking-head 目录到自己的 Codex skills 目录，刷新技能列表。保留 LICENSE；显示名称为「Vivienne 口播剪辑 · Vivienne 维护」。不依赖火山引擎账户。

先发现已有Python环境，检查能否 `import faster_whisper`；已有可用环境就复用。没有时在Skill目录外创建环境（Python 3.10+建议）：

```sh
python3 -m venv ~/.venvs/vivienne-talking-head
~/.venvs/vivienne-talking-head/bin/python -m pip install faster-whisper pillow numpy matplotlib librosa
```

另外安装当前系统的 FFmpeg/ffprobe（需字幕libass、libx264；HDR输入还需zscale/tonemap）。字体使用本机有权使用的中文字体。本包不携带模型、字体、视频或虚拟环境。

以下 `<PYTHON>` 是已检查可用的环境解释器，`<SKILL>` 是解压后的完整目录，不要照抄尖括号：

```sh
<PYTHON> <SKILL>/helpers/transcribe.py --doctor
# 首次没有模型时：只下载模型，音频不会上传
<PYTHON> <SKILL>/helpers/transcribe.py --doctor --download-model
# 已有模型目录也可指定
<PYTHON> <SKILL>/helpers/transcribe.py --doctor --model /实际模型目录
<PYTHON> <SKILL>/helpers/transcribe.py /实际视频.mp4 --edit-dir /本期工程 --model /实际模型目录
<PYTHON> <SKILL>/helpers/pack_transcripts.py --edit-dir /本期工程
```

后续不带 --download-model 就是仅用本地模型；也可通过 VIVIENNE_ASR_MODEL 设置名称或目录。新机器仍需安装依赖并准备模型，不承诺解压即运行。离线缺模型时停止并说明，不转云端收费服务。

这是规则与脚本分发包，需AI助手理解素材、决定剪辑和检查输出。不是脱离AI助手的独立一键剪辑应用。

第二版新增本地去音效交付辅助工具voice_only.py，需要独立干净口播音轨；支持方式见SKILL.md。包装执行时先读references/vivienne-style.md，字体和模型均由目标机器准备。
