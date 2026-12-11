# 本机资料与接续入口

## 本机位置

以下为用户明确授权的个人工作空间，首次调用先检查路径存在。其它电脑或路径移动时只需确认新的知识库根目录，不重新索取定位和全部原稿。

- 知识库根目录：/path/to/home/Documents/My Knowledge Base/My Knowledge Base
- 知识库规则：根目录下 schema/rules/AGENTS.md、schema/rules/SCHEMA.md；子目录规则也须遵守。
- 已有博主文稿：raw/resources/得到大脑/知识博主/；raw只读。
- 项目索引及指定博主池：wiki/projects/Vivienne/短视频选题/抖音对标雷达/抖音对标雷达.md；对应博主资料/博主-*.md。
- 当前账号定位：wiki/projects/Vivienne/Vivienne.md。
- 表达偏好：wiki/projects/Vivienne/短视频文案/表达体系（wiki）/Vivienne表达体系.md。
- 已有稿件/制作状态：wiki/projects/Vivienne/短视频文案/脚本索引.md。
- 项目输出：wiki/projects/Vivienne/短视频选题/抖音对标雷达/；证据在其 数据/ 子目录。
- 原始后台导出：/path/to/home/Downloads/数据表现_短视频全量指标.xlsx。
- 后台分析缓存：~/.local/share/vivi-douyin-radar/runs/2026-09-10-vivienne-baseline/backend_metrics.json；对应 report-backend.md。历史快照不能当今天的表现。
- 历史选题及反馈：~/.local/share/vivi-douyin-radar/topics.json；个人资料缓存 profile.json。最新明确的用户定位优先，缓存不覆盖原始定位。
- 历史采集：~/.local/share/vivi-douyin-radar/runs/，以及项目 数据/；同时检查才能避免重复采集。
- 审计日志：知识库 wiki/log.md。项目改动需追加记录。

以这些文件读取到的现状为准。当前定位的简要线索是“懂业务但不会代码，把自己的判断做成AI可执行的系统”；不据此杜撰用户经历、成绩或真实案例。

## 新对话第一轮

1. 读项目索引、定位、表达偏好和选题账本，定位最新报告及状态。
2. 读取原稿frontmatter与正文：creator、source_url、created_at、synced_at各自保留；用作品ID关联。相似姓名不自动合并，笔记只有标题或正文明显转写失败则降级为线索。
3. 按本轮时间/博主范围筛查，再查全部既有采集目录是否有同作品评论；新一轮排除已经采过的作品，补缺和用户指定刷新另行标记。
4. 可用原稿先分析；需要新评论时按collection.md检查适配器并有界请求。不得为了逐字稿再购买或调用已有正文的转写。
5. 交付report.md规定的两列表格，逐条说明选用理由及出处；保存新批次报告和证据，再登记候选，不把推荐记成用户采纳。

## 已配对文稿如何补评论

radar.py的collect是主页采集；不要为了已知视频ID重新扫描整页博主。现有detail子命令只取详情，不取评论。Agent可导入scripts/radar.py，使用Run、live_client、request和pages编排定向配对，共用同一个批次的20次请求预算：

- 详情：run.request('detail', {'share_url': 'https://www.douyin.com/video/'+video_id})。
- 评论：run.pages('comments', {'aweme_id': video_id}, 'comments', 30, 3)。
- 用video(item)保存真实指标、发布时间和author_id，用comment(row, video_id, author_id=...)规范化评论；按(video_id,cid)去重并保存coverage。
- 每次成功及时保存evidence.json；API失败或请求结果不确定时保留state.json与已完成结果，不清状态重试。
- 不重复向全部作品付费获取正文，逐字稿直接关联本地原稿路径。
- 这些是现有脚本的编排接口，不代表存在一键完成研究与选题的命令。

## 打包时的状态快照：2026-09-14

用途是定位断点，新对话应重新读下列文件，不能把快照当永久现状。

- 已确认输出样例：项目/2026-09-14-三个选题观点参考扩展.md。
- 最新候选：项目/2026-09-14-近一周文稿十个选题.md；25段参考，选题ID为2026-09-14-week-01至10。
- 最新采集：项目/数据/2026-09-14-近一周/state.json和evidence.json。
- 当时结果：45篇近一周日期的笔记、14个博主目录；仅1条作品核验发布时间与30条非作者评论。其余9题是文稿候选，未完成本轮评论与发布时间验证。
- 当时4次请求尝试，第二条详情transport_or_local_write_failed，状态uncertain；实际费用未知。成功缓存必须复用，不重新抓取那30条。
- 失败批次被脚本锁定，普通续跑不能跨过uncertain；若用户要求恢复，先读诊断并说明已知原因与结果不确定范围。未核实前不清记录、不换run绕过、不声称已修复。
- 早期真实配对证据：项目/数据/2026-09-13-完整配对/evidence.json；旧数据只能作历史补充。

## 输出范式

| 选题 | 观点参考 |
|---|---|
| 标题；一句选用理由，交代与账号及需求的关系 | 观点类型＋博主；原文几句话；作品链接；可借鉴之处。每个观点独立标注，可分行。 |

参考数量按证据确定，不固定2条或5条，重复合并。没有配对评论的标为“观点补充，未配对评论”。不以同一选题引用了多个文稿就声称多个评论区都验证了需求。求工具等领取口令是正向兴趣，不能等同购买或使用效果。

## 包与依赖

同电脑安装目录已存在：~/.agents/skills/vivi-douyin-radar（指向~/.local/share/vivi-douyin-radar/skill/vivi-douyin-radar），不要再装重复副本。
换电脑可把压缩包中的vivi-douyin-radar目录安装到目标环境的skills目录，更新本页根路径，再迁移用户自行选择的知识库及历史数据。
在线采集需要已安装dbs-video-extract/scripts/tikhub_api.py和本机TikHub配置；包不含该第三方适配器、API Key、原稿库、后台数据或采集缓存。只做离线分析不需要API Key。
