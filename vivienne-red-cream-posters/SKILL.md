---
name: artifact-template-vivienne-red-cream-posters
description: "Create an image using the Vivienne Red Cream Posters template and its retained reference file. Use when the user selects this template, names Vivienne Red Cream Posters, or explicitly invokes $artifact-template-vivienne-red-cream-posters. 复用 Vivienne 朱红外框、米白纸感、黑色宋体的商品海报风格；适用于红色米白主图、详情页、课程与咨询海报及生图提示词，不用于黄绿色品牌设计。"
---

# Vivienne Red Cream Posters

复用 Vivienne 的「朱红外框＋米白纸感＋黑色宋体」编辑式商品海报。以用户提供的四张正式成品为依据，不再以早期 AI 小程序样稿定义风格。保留参考原图，不修改它。参考图用于风格，不是固定商品文案。

## 正式成品入口（优先级最高）

设计前阅读 [四种成品拆解](references/finished-poster-layouts.md)，按内容选一种版式并查看对应图片。不要把四张混在一起，也不要不看图只重复“高级感”。以下四图优先于早期 `assets/reference.png`；旧图仅保留存档兼容，不作为本轮风格依据。

- 课程陪跑：`assets/finished-course.png`
- 包月诊断：`assets/finished-monthly-consulting.png`
- 社群订阅：`assets/finished-community.png`
- 单次咨询：`assets/finished-hourly-consulting.png`

这四张均是约 9:16 的详情式海报。1:1 主图是衍生布局，不能宣称已有同规格正式样图。

## Workflow

1. 按“正式成品入口”选择参考；所有路径相对于本 Skill。`artifact-template.json` 仅保留早期模板兼容信息。
2. 判断交付模式：用户说“文案”只输出文案；说“提示词”“给 image2 用”只输出可复制的完整生图提示词，不自动生成图片；说“直接生成/做图”才使用可用的 imagegen Skill 和工具，附带保留的 PNG 作为视觉参考。不要声称使用了工具无法选择的模型版本。
3. Treat the user's prompt and available sources as the content input. Do not invent factual claims merely to fill the composition.
4. Preserve the reference's visual language unless the user explicitly requests a deviation.
5. 生成图片时检查成品；只写提示词时检查内容、比例和布局约束，不声称已经验收图片。

## Fidelity

Preserve the reference image's composition, visual hierarchy, palette, typography, material treatment, lighting, and recurring brand elements.

User instructions control requested content and explicit deviations. The retained reference controls layout and formatting where the user has not requested a change.

## 固定视觉语言

- 朱红宽外框，米白内页，黑色大标题；整体像清爽的商业杂志、课程手册，不像科技展板。
- 标准化近似色值（不是参考图取样结果）：朱红 #B72B23，米白 #F5F0E4，墨黑 #211E19，正文灰 #66625C，细线 #D8D0C2。
- 米白占画面主体，纸张纹理与浅网格低对比，不干扰阅读。朱红用于外框、编号、章节名和重点价格。
- 外框、内页、黑色强调块均为直角。不要把它们改成圆角卡片、双层描边或悬浮阴影。
- 网格不是必需：课程/社群使用极浅方格，咨询使用更干净的纸纹。红框可有细微明暗变化，但不做强烈渐变。
- 大标题用有力量的宋体/中文衬线字，正文用清晰易读的黑体或宋体，最多两套字体。不用毛笔飞白字。
- 优先左对齐、统一边距、细分隔线和明确网格。主图可居中，不机械照搬长图结构。
- 最多一块显著墨黑底米白字区域，突出核心价值或痛点；不要整页黑底。
- 不默认加入紫色、绿色、蓝色撞色、霓虹、机器人、3D图标、复杂渐变、装饰性英文。需要英文时必须有实际内容作用。
- 保留足够留白，正文和边界说明手机上可读；参考图的密度是上限，不是必须填满。

## 版式选择

### 商品主图：默认 1:1

标题是视觉中心；一行副标题或核心利益；最多三到四个短卖点；底部放已确认的价格与行动引导。不要塞完整课程大纲和详情页。价格未提供则不编造。

### 商品详情页：默认 9:16

标题与价格区 → 一句痛点或价值 → 三到四个重点模块 → 必要服务说明 → 收尾行动引导。模块按产品调整，不强制凑齐。双栏适合短的适合人群/交付清单，步骤和详细说明适合单栏。

用户明确需要超长详情页才用 9:20 或约 1:3；正文过多时优先建议拆页或提供精简稿，不静默改变指定比例，也不把字缩到看不清。

### 课程、咨询、社群

可以使用“01｜适合谁”“02｜你能获得什么”“03｜如何交付”等朱红编号标题；标题按实际内容命名。课程强调学习成果，咨询强调能讨论的问题与边界，社群强调现有资源与服务范围。它们是可选结构，不是额外承诺。

## 文案与变量

- 以当前用户确认的文案为准。参考图中的“Vivienne的AI圈”、AI小程序、价格、场景均为旧商品内容，不自动复制。
- 品牌名仅在用户提供或明确要求时出现；提供“Vivienne的AI圈”就逐字保留，不自行改名。
- 商品名、价格及单位、受众、卖点、服务周期、咨询频次、原价和优惠均为变量。不要套用历史价格或擅自创造折扣、销量、见证、保收益承诺。
- 用户要短文案时突出一个价值、少量卖点，不写冗长介绍。已有完整定稿不能擅自删改承诺或重要限制；需要精简先明确提供精简版本。
- 无真实二维码素材时，不生成伪二维码；仅用户需要时留空白占位，说明后期添加。
- 第三方截图只借鉴排版，不复制人物身份、商标、报价、二维码或业绩。

## 可复制生图提示词骨架

填写以下骨架后输出单个代码块；主图和详情页分别给独立提示词，不合成一张拼图。仅将最终文案放进“画面文字”区域，不能让占位符、Markdown星号或排版说明变成画中文字。

```text
生成一张[用途]，比例[实际比例]，简体中文，适合手机阅读。
视觉参考：朱红宽外框、米白纸张内页、极浅网格、墨黑宋体大标题、朱红章节编号、细分隔线；清爽克制的编辑式商业海报。米白为主体，黑底反白仅用于一处关键强调。不要紫绿撞色、霓虹科技、机器人、毛笔字或繁复装饰。
排版：[根据本次内容写清顶部、中部、底部的位置和主次；保证边距和留白。]
画面文字（逐字准确，不新增文案）：
[本次已确认的标题、副标题、卖点、价格及必要说明]
质量要求：汉字清晰，无错别字、乱码、裁切、溢出或文字重叠。品牌与价格单位准确。不生成未提供的二维码、人物、销量或保证性承诺。只输出平面海报，不出现手机外壳、电商页面按钮或截图界面。
```

## 验收

确认：交付模式正确；比例正确；标题优先级清晰；朱红米白基调不漂移；品牌和金额来自当前任务；所有重要文字完整；服务限制可读；没有旧商品信息残留。实际出图时查看图后再交付，发现错字或版式问题要修正或明确说明尚未通过。
