# 安装与执行

本版本面向 macOS。复制整个技能目录到 `~/.codex/skills/vivienne-fashion-lookbook`，用 Python 3.12 的独立环境安装 `python -m pip install -r requirements.txt`。另需 FFmpeg 和 FFprobe 在 PATH 中，支持 libx264、AAC。排版使用 macOS Supplemental 字体 Snell Roundhand、Georgia、Arial、Songti。即梦生成需另装 dreamina-canvas CLI 和已登录的指定个人 profile。离线制表、测试、渲染无需联网。脚本按当前目录为本 Skill 根目录举例。所有私有文件输出在独立项目目录。

## 1. 本地制作分镜

```sh
python scripts/lookbook.py --job "$JOB" --sku "$SKU" --product "$PRODUCT" --garment "$GARMENT" --styling "$STYLING" --mode preview --style "$STYLE"
```

JOB 是本款未创建过的独立目录，PRODUCT 为本地商品图文件。GARMENT 写色号、版型、售卖范围和需要锁定的细节，STYLING 只写搭配。可省略 --style，启用文字场景。STYLE 是用户可用的风格图目录，试片需 03.png、angle.png，全片还需 01.png 至 16.png。优先采用首版已确认的干净生成图。不要把他人作品或无使用许可的图片随包分发。模式 full 会创建 19 个分镜任务，preview 创建 3 个。检查 plan.json 提示词，尤其排除款式冲突。首次云端绑定后不直接改计划。

## 2. 即梦生成

先用当前即梦技能执行渠道简报、检查指定 profile 登录态。以下 PROFILE 与 ACCOUNT 必须由用户的现行项目约定或实际确认提供。所有命令显式绑定二者。仅在获得相应素材的上传授权后使用 quote，它会创建画布、上传参考和创建未运行节点。account 只查身份和余额。未获生成额度时停在报价，旧额度不继续使用。

```sh
canvas() { python scripts/canvas.py "$JOB" "$@" --profile "$PROFILE" --account "$ACCOUNT"; }
canvas account
canvas quote 03
canvas submit 03 --approved-limit "$LIMIT"
# 报告已成功提交和画布链接后再等待
canvas fetch 03
```

检查 03 是否与商品一致，再按上面同样的 quote、submit、fetch 三步做 angle，检查通过后才做 A。全片另做 B 和 01 02 04 05 06 07 08 09 10 11 12 13 14 15 16。命令支持同批多个分镜名。只在参考已核验后批量执行。零额度只走本地脚本。每次的 LIMIT 都是本批**累计**上限。历史示例为单图 6、单视频 20，试片 2 图 1 视频合计 32，全片 17 图 2 视频合计 142。后续按实时定价核对剩余额度能否完成这一档，价格不匹配先停。每次出片后查余额、回执和项目，区分报价、预留、实扣。

同一 JOB 复用已有节点和回执，提交前先预留。无返回、异常扣款或身份失效时核对原画布和提交 ID，不能换号、删回执或新建批次重扣。首尾帧模式用首图锁 3:4，CLI 兼容参数仍传竖屏，下载后实测比例。未通过人工目检的内容不要扩成全批。

## 3. 本地渲染

已有同款合规素材可跳过云端，放入 JOB/assets，命名与计划一致。试片需要 9:16 全身图 03.png 和 3:4 的 5 秒动作 A.mp4。全片需要 01.png 至 16.png 和两段 3:4 的 5 秒动作 A.mp4、B.mp4。复制原件时不要把其他格式改后缀冒充 PNG。若处理的是现有镜拍，先独立取景检查是否切掉商品，标注是剪辑测试。

```sh
python scripts/render.py "$JOB" --name v1
```

输出到 JOB/edit/v1，已有版本换 --name。默认本地合成约 125.7 BPM 的节拍试听，自带 30 ms 首尾淡化。用 --music 指定有权使用且够长、起拍一致的音轨。常见单肩和非对称词会自动禁镜像。对未在文字里写出的方向性结构，在生成计划或渲染时用 --no-mirror。默认时间表在 timing.json，逐段编码后直接拼接，原始画面不拉伸。检查 lookbook.mp4、edl.json、checks/report.json 与 checks/cuts.jpg，并在彩色画面复查商品和各景光线。动作材质漂移或手脚异常时保留源文件，不擅自付费重做。
