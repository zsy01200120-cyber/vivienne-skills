# v4.3 独立测试门禁

## 范围与文件

使用 Python 3.9+ 标准库。新建独立目录作为 JOB，将 `.isolated-test-job` 的内容写成 `v4.3-test`。脚本不创建 job、不安装 Skill、不操作剪映、不运行旧的 build/install 脚本。

JOB 输入：`edit-plan.json`、`packaging-events.json`、实际草稿的复制件 `draft_content.json`。
JOB 输出：`qc-report.json`、显式记录后才出现的 `review-records.json`、交付时的 `DELIVERY.md`。
证据文件单独放在 JOB 内。不要把测试 job 放到原草稿目录或正式 Skill 目录；不要把输出设成软链接。支持资源绝对路径或相对 JOB 的路径；媒体、字体、动画资源只读计算内容指纹。资源目录内文件也计入指纹。

首版仅支持单个源视频、正常速度、一个非空主视频轨，按源时间顺序拼接。重复源片段、倒放、变速、多视频轨、其他非空轨道和不支持的关键帧必须报告不支持。音频轨仅适配逐事件音效，不把任意 BGM 当作已检查音效。没有适配的结构不可强行放行。

## 计划格式

时间全部使用整数微秒，源片段为 `[in_us, out_us)`。`fps` 使用有理数，29.97 使用 `30000/1001`，不能一律写30。尺寸是实际显示画幅。`source.duration_us` 来自素材探测，`source.sha256` 来自实际文件内容；检查器验证内容哈希，但不内置媒体解码，元数据正确性仍需源片探测证据。

```json
{
  "version": 1,
  "fps": {"num": 30, "den": 1},
  "canvas": {"width": 1080, "height": 1920},
  "source": {"path": "source.mp4", "sha256": "实际文件SHA256", "duration_us": 10000000},
  "clips": [
    {"id": "c1", "in_us": 1000000, "out_us": 2000000, "reason": "保留完整首句"},
    {"id": "c2", "in_us": 4000000, "out_us": 6000000, "reason": "保留末遍完整take"}
  ]
}
```

事件必须覆盖全部黄字字幕，包括不带音效的次要黄字。音效绑定用原生 segment ID，不能用数组 zip 对应；主次不决定一定要上哪些效果。

```json
{
  "version": 1,
  "events": [{
    "id": "e1", "phrase": "重点短语", "reason": "段落结论", "tier": "primary",
    "anchor": {"clip_id": "c2", "source_us": 4500000},
    "caption_segment_id": "实际字幕片段ID",
    "sound": {"segment_id": "实际音频片段ID", "onset_us": 100000},
    "animation": true,
    "zoom": {"mode": "dynamic", "scale": 1.05,
      "reset": {"clip_id": "c2", "source_us": 5500000}}
  }]
}
```

无音效/无放大用 `null`；无动画用 `false`；次要重点用 `secondary`。`onset_us` 是音效源文件内选定的可听起音 H，不是人声时间；实际起音 = 音效 target.start + H − 音效 source.start。实际起音必须在裁切音效区间内，与人声源字头映射结果误差不超过一输出帧。此数值正确不等于已试听。

放大 `reset` 锚定下一完整句首，不按字幕换行或切口猜测。dynamic 在 A 帧为1、A+2帧达到目标、保持至B前一帧，B帧为1；static 从A帧到B前一帧保持目标。检查所有输出帧的倍率，检测同句切段后重复推近或提前复位。正常帧预期1，额外静态倍率必须与一个事件对应。native adapter 限源绝对微秒坐标、线性 `KFTypeScaleX`，无法据 JSON 确认其他版本的时域时不得改个标记就称通过。

## 日常命令

以下在本 Skill 根目录运行，JOB 替换为本次独立测试目录的绝对路径：

```bash
python3 scripts/gate.py check --job JOB
python3 scripts/gate.py deliver --job JOB
python3 scripts/gate.py deliver --job JOB --require-reviewed
```

退出0：本命令成功，仍应读取 `decision`，不能推断已视听通过；2：输入/结构/当前人工审核失败；3：要求完整验收但还有未验证或失效审核。

报告的 `events` 给出真实源字头对应的 `output_us`、`output_frame`，音效的 `expected_sound_start_us`，放大的 `start_frame/settle_frame/reset_frame`。修改剪辑后应重新生成测试轨道，不能只改报告。

## 记录真实审核

检查项：`semantic_review`（实拍与意图）、`native_preview`（安全区与动画全程）、`cut_listening`（逐切口）、`sfx_listening`（逐音效）、`full_listening`（整片）。没有音效时不要求音效试听，但其他项不能省。

只有完成对应真实检查后才能记录。证据可为带时间码的真实审查记录，并引用同 job 中的截图、音频样本或实际播放记录。不得用一张波形、生成日志、空文件或“测试通过”文字冒充试听。记录内容的真实性依赖执行者诚实，本地 CLI 不提供身份认证，也不能防止人为伪造 review-records。

```bash
python3 scripts/gate.py record-review --job JOB \
  --check native_preview --status pass \
  --evidence evidence/native-preview.md \
  --reviewer "本次实际审核者" --note "检查时间段与实际观察" \
  --fingerprint "本次检查后qc-report.json中的完整fingerprint"
```

状态支持 pass/fail；没检查不提交记录，保留 unverified。新记录只对提交的当前指纹有效；计划、事件、草稿、资源、检查器改动会使旧记录 stale，证据内容或存在性改变也会 stale。首版全部人工审核保守失效。修复后重新看/听并追加记录，不能复制旧的 pass。`qc-report.json` 每次重算，直接修改它不会改变交付决定。若已存在旧 DELIVERY.md，后续检查会撤销该说明，需重新运行 deliver。

## 接入生成器

生成器可从同目录导入 `Timeline`，用 `at({clip_id, source_us})` 查询精确输出时间、`frame(...)` 查询最近输出帧。找不到锚点抛 `ANCHOR_REMOVED`，不得捕获后吸附到别处。端点映射仅给裁切区间终点用 `at(anchor, allow_end=True)`；重点和句首锚点仍严格半开。

本测试版未替换任何旧生成器。先在独立工程生成草稿复制件，建立该草稿实际 segment ID 绑定，然后调用本入口核验。生成器必须与计划共享同一个时间映射；检查器只读比对，发现问题不会替用户改原草稿。
