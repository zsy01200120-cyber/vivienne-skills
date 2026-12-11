# 采集操作

## 位置与命令

找到本 Skill 目录，将下面的 `<skill>` 替换为其绝对路径，路径有空格时正确引用。Python 3.9+，标准库，无须安装第三方包。数据目录独立于当前工作目录。

```sh
python3 <skill>/scripts/radar.py doctor
python3 <skill>/scripts/radar.py collect '抖音主页 URL 或分享文案' --comments 30
python3 <skill>/scripts/radar.py collect '同一个主页' --run '/绝对路径/runs/原批次' --videos 30 --comment-videos 5 --comments 30
python3 <skill>/scripts/radar.py replies --run '/绝对路径/runs/批次' --video '作品ID' --comment '已采集一级评论ID'
```

批次生成路径由命令输出；每个批次有 state.json（请求记账）、cache/（成功缓存）、evidence.json（最小分析数据），报告另存 report.md。cache 属于原始数据，不就地改写。追加分析标签单独保存。普通续跑不会更新已缓存数值；用户要刷新时新批次保留旧快照，明确重新收费。

默认作品按接口 sort_type=0 抓取，最多 30 条（可设 1–50）；只对非置顶、aweme_type=0 的普通视频自动选评论样本。按点赞＋收藏＋分享的绝对量取前 3，再用最新视频补足 5，去重。该排序偏向高互动，仅作为采样启发，不是爆款得分。置顶和其它类型仍保留在作品数据里，分别分析。只有一条作品时也可完成小样，不能跨账号补足。

用户流程每条最多 30 条一级评论（必须显式传 --comments 30；采集器未传参的旧默认仍为50）、3 页、每页请求 20；可能少于目标。排序是 API 默认顺序，不能说“最新评论＋热评双样本”。嵌套在一级评论里的 reply_comment 不纳入标准样本，以单独回复命令返回的回复为准。报告分开报一级与回复数，并说明这个口径。

回复命令每次最多 20 条、1 页，仅支持已入样的父评论，计入原批次同一个 20 请求硬上限。Agent 默认最多选择 3 个有分析价值的父评论。作者回复标为作者立场或自述，不计入消费者需求分母。

## 停止与费用

- `budget_exhausted`：输出部分报告，不新建批次绕过限额。
- `sample_limit` / `page_limit`：达到采样上限，非全量。
- `api_no_more`：本次接口无后页，非所有删除、折叠、权限评论均可见。
- `no_progress` / `cursor_stalled`：重复分页停止，显示已去重条数。
- `api_error_*` / `upstream_error` / `schema_changed_*`：停该批付费请求。尤其 401、402、403、429 不能自动重试。
- `uncertain` / `pending`：可能已计费；先查已有缓存、账单或故障，不清状态强行重跑。新请求需要明确恢复意图。
- run 锁防同一批次并发。两批同时执行会各有预算，因此不要并行开多个采集批次。

每次请求先持久化 pending，成功后存缓存；失败也占一个尝试额度。脚本记录的是数据工具尝试次数；MCP 握手、重定向不在该数字里。actual_cost 默认 null，不能写 0 元或把历史单价乘法当本次账单。用户明确提供当前单价时可列“估算”，实际费用仍需账单。不要为每页查询计费接口。

## 离线回放

已有小批量文件可回放：

```sh
python3 <skill>/scripts/radar.py replay '/已有采集文件夹' --run '/独立数据目录/runs/新回放批次'
```

输入 posts.json、selected-comments-{作品ID}.json（数组）、replies-{作品ID}-{父评论ID}.json（TikHub 响应）。仅用于已授权本地数据。保留源路径与 SHA256；原文件不变。回放请求数为 0，不能描述为重新抓取或新鲜热点，也不能推算历史账单。标准回放忽略内嵌回复，统一去重 (video_id,cid)。无原始分页记录时说明覆盖信息缺失。

试用验收：每批记录是否完整、失败原因、重复请求情况、样本量、选题采纳／放弃理由。建议完成至少 5 次不同账号或不同日期的手动试用后评估，再决定日更；知识库读取与项目归档已获授权。该建议不创建计划任务。


## 0.1.2 Detail and empty-response handling

Use detail requests for single-video metadata; do not wrap them as posts. Command: python3 <skill>/scripts/radar.py detail --run <existing-run> --video <id>. Requests share the same run budget and successful cache. Filtered items are unavailable; reason codes are retained without guessing their meaning. Terminal successful null comments normalize to an empty list; missing fields and nonterminal nulls still fail. Structural diagnostics store types and codes only. Never clear prior failed requests or create new runs to bypass limits. Regression check: python3 <skill>/scripts/test_regression.py. External MCP transport stability is not fixed by this patch.
