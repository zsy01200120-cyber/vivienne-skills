# 剪映交付

动效成片作为一个视频轨；口播字幕作为独立文字轨；Remotion源工程保留。不要称所有卡片元素都能在剪映单独改。

包内 `scripts/create_jianying_draft.py` 来自用户提供的原包装器。依赖兼容的 pyJianYingDraft、pymediainfo 与系统 MediaInfo；Mac桥接需已有兼容后端。优先复用目标机器已验证的运行环境，未知依赖先报告具体限制，不宣称零依赖通用。

配置JSON：draft_root是本次工作目录下新建的草稿输出根目录；draft_name使用新的名称；source_video指向Clean无字幕成片；captions_json指向已校对字幕；subtitle_size默认5.6；subtitle_y默认-0.72；subtitle_max_line_width默认0.84；subtitle_border_width默认18。Windows原包装器可 `python create_jianying_draft.py --config CONFIG`。先检查该脚本的进程与目录逻辑是否适用于本机。

Mac有现成桥接时，使用 `scripts/create_mac_draft.py CONFIG --bridge-root BRIDGE --app APP [--cover PNG]`；本Skill默认交付已导入本机的草稿，当前剪辑请求即包含登记时加 `--register`；只有用户明确只要本地文件或草稿包时不登记。桥接必须提供ensure_idle/publish及兼容vendor依赖。脚本先检查剪映空闲，保留旧草稿和索引，创建新草稿。退出剪映用原生UI并确认退出；用户正在编辑时不要强制结束进程。

Mac原生平台字段读取安装App的Info.plist版本，写入draft_content与draft_info。封面可选；没有封面不要报生成失败。结构通过不等于原生可用；登记后检查首页、加载时间线、首尾预览和字幕编辑框，分别记真实状态。

V6的已知状态仅为结构通过、登记及首页可见，未在本轮核对字幕编辑框；不继承旧版检查结果。不同剪映版本可能不兼容，保持工作目录草稿和源工程作为可恢复资产。

导入完成门槛：草稿在首页可见、原生加载时间线、首尾画面和代表性文字编辑框检查，不继承旧版本验证。可编辑字幕的字号、位置、颜色、背板也要在原生UI核对；TextBackground应通过适配器对象生成（不仅写背景颜色字段），检查背景开关/样式flag是否启用。V4测试中仅写背景字段未启用UI背景，已用原生全字幕背景开关修正。未来使用支持的TextBackground构造并实读检查。
