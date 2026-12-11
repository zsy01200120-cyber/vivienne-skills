# 公众号排版组件库 —— 橙章

> **使用说明**：本组件库为「橙章」主题，所有组件使用**内联样式**，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：暖橙编辑部风——米橙底 + 白卡黄框 + 橙色胶囊标题条。核心识别符号是**章节标题条**：一条橙色胶囊、左端压着一枚黄色圆印章、印章里是白色汉字数字（一/二/三）。整套语言只有四色：橙 `#FE8025`、黄 `#FFC800`、米橙 `#FFF0DE`、白；红色 `#BC0103` 只留给"结论句"，全文不超过 4 处。信息密度中等、分节节奏强，适合产业链拆解、投资方法论、行业深度长文、读书笔记。
>
> **公众号平台限制须知**：
> - ❌ 不支持 `<style>`/`<script>`/`<div>`、CSS class/id、`position:fixed/absolute`、`float`、`@media`/`@keyframes`、`display:grid`、CSS 变量、**渐变背景**
> - ✅ 支持内联 `style`、`display:flex`、`border-radius`、`<section>/<p>/<span>/<strong>/<img>/<h3>`
>
> **WeChat 兼容铁律**（本主题组件全部已按此写好，改动时必须遵守）：
> - 所有容器一律 `<section>`，不要用 `<div>`（会被剥离导致整段样式丢失）
> - 所有文字节点必须用 `<span leaf="">文字</span>` 包裹
> - 本主题**不用表格**搭标题条——实测 `<section>` + 负边距与 table 版渲染完全一致（同为 55.6px 高、圆压边 50%），少一层标签更稳
> - 背景一律纯色，**没有一处渐变**（渐变会触发公众号 `darkmode-no-gradient` 检测）

---

## 设计变量速查表

```
页面底色：      #FFF0DE   米橙（卡与卡之间的呼吸层）
卡片底：        #FFFFFF   纯白
卡片描边：      #FFCA00   1px 亮黄细框（本主题最显眼的骨架线）
标题条底色：    #FE8025   主橙，纯色
圆印章底色：    #FFC800   亮黄，纯色
浅橙底块：      #FFF4E5   小结块 / 署名块
大标题色：      #333333
正文色：        #3F3F3F
导语文字：      #4A4A4A
弱化文字：      #999999
结论红：        #BC0103   只给结论句，全文 ≤ 4 处
正文加粗：      #1A1A1A   数据/名词强调
分割线浅：      #EEEEEE   标题区下方
分割线深：      #E0CDB2   结尾合规区上方
细分隔（卡内）：#F2E6D4
```

**字号与节奏（照抄，不要凭感觉调）**

```
大标题          24px / 行高 1.45 / 字重 500
栏目行          12.5px / #999999
导语正文        14px / 行高 1.95
章节条标题      17px / 行高 42px / 字重 700 / 白色
章节条高度      55.6px（padding 6 + line-height 42）
圆印章          42px，压住条左边缘 50%（margin-left:-21px）
正文            15px / 行高 1.9 / 两端对齐
小结块正文      14.5px / 行高 1.85
署名            13px / 行高 1.9
CTA             主行 16px 粗 / 副行 15px 粗
合规声明        12px / 行高 1.95 / #999999
标题区到导语    18px；章节条之间 26px；条到卡 12px；卡到卡 18px
```

字体栈：`-apple-system,BlinkMacSystemFont,'PingFang SC','Helvetica Neue','Microsoft YaHei',sans-serif`

**正文关键词标记**（对应 theme-index"正文下划线 CSS"列）：`border-bottom:2px solid #FFCA00;font-weight:600;color:#1A1A1A;`——黄下划线是本主题的标记层语言，和卡片黄框、圆印章同源。

---

## 组件 1 全局容器

**用途**：包裹全文，定页面底色与字体栈。

```html
<section style="background:#FFF0DE;padding:0 0 34px;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Helvetica Neue','Microsoft YaHei',sans-serif;">

  <!-- 依次放入：组件2 标题区 → 组件3 导语卡 → (组件4 章节条 + 组件5 正文卡) × N → 组件11 署名 → 组件12 装饰条 → 组件13 CTA → 组件14 END → 组件15 合规声明 -->

</section>
```

---

## 组件 2 标题区 title-block

**用途**：文章开头。白底通栏，大标题 + 一行灰栏目字 + 一条灰细线。栏目字里用主橙点出主题词。

**可替换字段**：`{{文章标题}}` `{{栏目名}}` `{{主题词}}`

```html
<section style="background:#FFFFFF;padding:30px 20px 20px;">
  <h3 style="margin:0 0 12px;font-size:24px;line-height:1.45;font-weight:500;color:#333333;letter-spacing:0.2px;"><span leaf="">{{文章标题}}</span></h3>
  <p style="margin:0 0 18px;font-size:12.5px;color:#999999;letter-spacing:0.4px;"><span leaf="">{{栏目名}}</span>&nbsp;&nbsp;<span style="color:#FE8025;"><span leaf="">{{主题词}}</span></span></p>
  <section style="height:1px;background:#EEEEEE;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></section>
</section>
```

---

## 组件 3 导语卡 intro-card

**用途**：文章开头的摘要/立论。白底 + 1px 黄框，卡内小标题前有三根橙黄竖条 icon（左黄短、中橙高、右黄中），小标题下一条浅分隔线，再放一到两段导语。

**可替换字段**：`{{卡内小标题}}` `{{导语段落}}`

```html
<section style="padding:18px 18px 0;">
  <section style="background:#FFFFFF;border:1px solid #FFCA00;padding:18px 16px;">
    <p style="margin:0 0 10px;font-size:13px;font-weight:700;color:#FE8025;letter-spacing:0.5px;"><span style="display:inline-block;margin-right:8px;font-size:0;line-height:0;vertical-align:middle;"><span style="display:inline-block;width:3px;height:10px;background:#FFCA00;margin-right:2px;vertical-align:bottom;"></span><span style="display:inline-block;width:3px;height:17px;background:#FE8025;margin-right:2px;vertical-align:bottom;"></span><span style="display:inline-block;width:3px;height:13px;background:#FFCA00;vertical-align:bottom;"></span></span><span leaf="">{{卡内小标题}}</span></p>
    <section style="height:1px;background:#F2E6D4;font-size:0;line-height:0;margin:0 0 14px;"><span leaf="">&nbsp;</span></section>
    <p style="margin:0 0 12px;font-size:14px;line-height:1.95;color:#4A4A4A;text-align:justify;"><span leaf="">{{导语第一段}}</span></p>
    <p style="margin:0;font-size:14px;line-height:1.95;color:#4A4A4A;text-align:justify;"><span leaf="">{{导语第二段}}</span></p>
  </section>
</section>
```

**注意**：导语段落里的结论句用红字加粗（见组件 6 的第三种），一段最多一句。

---

## 组件 4 章节标题条 section-bar（本主题的核心组件）

**用途**：每个大章节的标题。橙色胶囊通栏，左端直角、右端 26px 圆角；黄色圆印章压在左端外侧，圆内是**白色汉字数字**。这是整套主题的识别符号，不要改形。

**可替换字段**：`{{汉字数字}}`（一/二/三/四/五…）`{{章节标题}}`

```html
<section style="padding:26px 18px 0 30px;">
  <section style="background:#FE8025;border-top-right-radius:26px;border-bottom-right-radius:26px;padding:6px 26px 6px 0;font-size:17px;font-weight:700;color:#FFFFFF;line-height:42px;">
    <span style="display:inline-block;width:42px;height:42px;line-height:42px;border-radius:50%;background:#FFC800;color:#FFFFFF;font-size:23px;font-weight:900;-webkit-text-stroke:1.9px #FFFFFF;text-align:center;margin-left:-21px;vertical-align:middle;"><span leaf="">{{汉字数字}}</span></span><span style="padding-left:20px;vertical-align:middle;"><span leaf="">{{章节标题}}</span></span>
  </section>
</section>
```

**四个不能动的数**（改了就不是这个风格了）：

| 参数 | 值 | 为什么 |
|---|---|---|
| 外层 `padding-left` | 30px | 圆伸出条外 21px，留 30 才不贴屏幕边 |
| 圆直径 | 42px | 必须小于条高 55.6px（比例 0.76），圆才不会溢出、左端方角才干净 |
| `margin-left` | -21px | 圆压住条左边缘 50%，像印章盖上去；只挨着不压会显得是"球 + 条" |
| 右端圆角 | 26px | 条高的一半，正好胶囊；**左端必须直角**，四角都圆会在左上角露出缺口 |

---

## 组件 5 正文卡 body-card

**用途**：章节正文。白底 + 1px 黄框，卡内可放多段。段间 16px，末段 `margin:0`。

**可替换字段**：`{{正文段落}}`

```html
<section style="padding:12px 18px 0;">
  <section style="background:#FFFFFF;border:1px solid #FFCA00;padding:20px 18px;">
    <p style="margin:0 0 16px;font-size:15px;line-height:1.9;color:#3F3F3F;text-align:justify;"><span leaf="">{{正文第一段}}</span></p>
    <p style="margin:0;font-size:15px;line-height:1.9;color:#3F3F3F;text-align:justify;"><span leaf="">{{正文第二段}}</span></p>
  </section>
</section>
```

---

## 组件 6 正文内强调（三种，按语义选，不要混用）

**6a 数据/名词加粗**（最常用，一段 1–3 处）

```html
<strong style="color:#1A1A1A;"><span leaf="">{{数据或名词}}</span></strong>
```

**6b 关键词黄下划线**（标记层，一段 1–3 个短语）

```html
<span style="border-bottom:2px solid #FFCA00;font-weight:600;color:#1A1A1A;"><span leaf="">{{关键词}}</span></span>
```

**6c 结论红字**（锚点层，全文 ≤ 4 处，一段最多一句）

```html
<strong style="color:#BC0103;"><span leaf="">{{结论句}}</span></strong>
```

---

## 组件 7 金句小结块 quote-summary

**用途**：卡内的"一句话小结"。浅橙底，标签是红字加 3px 黄下划线，正文整段红字。放在正文卡内部最后一段之后。

**可替换字段**：`{{小结标签}}`（默认「一句话小结」）`{{小结正文}}`

```html
<section style="background:#FFF4E5;border-radius:4px;padding:16px 16px 18px;">
  <p style="margin:0 0 10px;font-size:15px;font-weight:700;color:#BC0103;letter-spacing:0.5px;"><span style="border-bottom:3px solid #FFCA00;padding-bottom:2px;"><span leaf="">{{小结标签}}</span></span></p>
  <p style="margin:0;font-size:14.5px;line-height:1.85;color:#BC0103;text-align:justify;"><span leaf="">{{小结正文}}</span></p>
</section>
```

---

## 组件 8 浅底提示块 tip-block

**用途**：需要单独拎出来的一段旁注/前提说明（非结论）。浅橙底 + 左侧 3px 橙竖条。比金句块轻，不抢红字的戏。

```html
<section style="padding:12px 18px 0;">
  <section style="background:#FFF4E5;border-left:3px solid #FE8025;padding:14px 16px;">
    <p style="margin:0;font-size:14px;line-height:1.9;color:#6B5B4A;text-align:justify;"><span leaf="">{{提示内容}}</span></p>
  </section>
</section>
```
**放进正文卡内部**时，去掉外层那层 `padding:12px 18px 0` 的 `<section>`，只保留带浅橙底的那层。

---

## 组件 9 配图 image

**用途**：正文配图。**默认不铺满**：按图片自身尺寸显示、居中，大图缩到容器宽、小图保持原尺寸。圆角 4px。

**注意**：`alt` 里有真实说明文字才加说明，空 alt 不要编造。

```html
<section style="padding:14px 0 0;text-align:center;">
  <img src="{{图片地址}}" alt="{{图片说明}}" style="max-width:100%;height:auto;display:inline-block;border-radius:4px;vertical-align:middle;">
</section>
```

---

## 组件 10 分割线 divider

**用途**：章节内需要强分隔时使用，克制使用（本主题主要靠留白分节）。

```html
<section style="padding:20px 18px 0;">
  <section style="height:1px;background:#E0CDB2;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></section>
</section>
```

---

## 组件 11 署名块 author-block

**用途**：作者自述。浅橙底无框，13px 暖灰字，人名用主橙，一句话定位用红字。全文只出现一次，位置在最后一个正文卡之后。

**可替换字段**：`{{署名}}` `{{一句话身份}}` `{{定位句}}`

```html
<section style="padding:24px 18px 0;">
  <section style="background:#FFF4E5;padding:16px 16px;">
    <p style="margin:0;font-size:13px;line-height:1.9;color:#6B5B4A;text-align:justify;"><span leaf="">我是 </span><strong style="color:#FE8025;"><span leaf="">{{署名}}</span></strong><span leaf=""> · {{一句话身份}}，只做一件事——</span><strong style="color:#BC0103;"><span leaf="">{{定位句}}</span></strong><span leaf="">。</span></p>
  </section>
</section>
```

---

## 组件 12 结尾装饰条 ending-strip

**用途**：署名之后、CTA 之前的视觉分隔。左端一个橙色实心小方块，中间一条浅棕细线，右端一个小橙圆点。用 `display:flex` 实现，实测与表格版渲染一致。

```html
<section style="padding:32px 18px 0;">
  <section style="display:flex;align-items:center;">
    <span style="display:inline-block;width:22px;height:22px;background:#FE8025;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
    <span style="display:inline-block;flex:1;height:1px;background:#DCC6A8;margin:0 10px;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
    <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#FE8025;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></span>
  </section>
</section>
```

---

## 组件 13 结尾 CTA cta-center

**用途**：引导关注/回复关键词。居中两行：黑粗主行 + 橙红副行。

**可替换字段**：`{{CTA主行}}` `{{CTA副行}}`

```html
<section style="padding:28px 18px 0;text-align:center;">
  <p style="margin:0 0 10px;font-size:16px;font-weight:700;color:#333333;"><span leaf="">{{CTA主行}}</span></p>
  <p style="margin:0;font-size:15px;font-weight:700;color:#FF6A1F;"><span leaf="">{{CTA副行}}</span></p>
</section>
```

---

## 组件 14 结束标记 end-mark

**用途**：`-END-`，橙色居中。CTA 之后、合规声明之前，固定这一段。

```html
<section style="padding:26px 18px 0;text-align:center;">
  <p style="margin:0;font-size:15px;font-weight:700;color:#FE8025;letter-spacing:1px;"><span leaf="">-END-</span></p>
</section>
```

---

## 组件 15 合规声明 compliance-note

**用途**：全文最后一块。一条浅棕细线 + 灰色小字合规声明。**这段文字属于合规内容，逐字保留原样，不要改写、不要美化、不要拆行**；机构名、许可证编号、投顾编号必须来自用户提供的原文，缺了就留空问用户，绝不编造。

```html
<section style="padding:16px 18px 0;">
  <section style="height:1px;background:#E0CDB2;font-size:0;line-height:0;"><span leaf="">&nbsp;</span></section>
</section>
<section style="padding:18px 18px 0;">
  <p style="margin:0;font-size:12px;line-height:1.95;color:#999999;text-align:justify;"><span leaf="">{{合规声明原文}}</span></p>
</section>
```

---

## 完整文章模板骨架

```
组件1 全局容器
├─ 组件2 标题区（白底）        ← 大标题 + 栏目行 + 灰细线
├─ 组件3 导语卡（白卡黄框）     ← 卡内小标题 + 两段导语
├─ 组件4 章节条「一」          ← padding-left 30
├─ 组件5 正文卡                ← 可含 组件6 强调 / 组件7 小结 / 组件8 提示 / 组件9 配图
├─ 组件4 章节条「二」
├─ 组件5 正文卡
├─ …（章节条与正文卡交替，共 3–6 节）
├─ 组件11 署名块（浅橙底）
├─ 组件12 结尾装饰条
├─ 组件13 CTA
├─ 组件14 -END-
└─ 组件15 合规声明（细线 + 灰字）
```

**骨架要点**

- 章节条与正文卡**必须成对**，正文卡永远紧跟在它所属的章节条下面（间距 12px）
- 章节条之间隔着上一节的正文卡，间距 26px
- 卡片与卡片之间不留空行，靠各自的 `padding-top` 控制节奏
- 署名块只有一处，不要在每个章节末尾重复
- 结尾四件套顺序固定：装饰条 → CTA → -END- → 合规声明

---

## 文章类型 → 组件组合配方表

| 文章类型 | 识别特征 | 核心组合 | 点缀组件 |
|---|---|---|---|
| 产业链/行业拆解 | 多环节、多数据、有"第一步/第二步" | 组件3 导语卡 + 每节「组件4 + 组件5」，节末用组件7 小结 | 组件6a 数据加粗（每段 1–2 处）、组件8 提示块 |
| 投资方法论/读书笔记 | 讲框架、讲步骤、有金句 | 同上，但每节必收一个组件7 金句小结 | 组件6c 红字结论（全文 2–4 处） |
| 深度观点/复盘 | 论证推进、结论鲜明 | 组件3 导语卡（立论）+ 3–4 节「组件4 + 组件5」 | 组件6c 红字（结论）、组件8 提示块 |
| 盘点/清单 | 并列条目多 | 组件3 + 每节「组件4 + 组件5」，条目走正文卡内的分段 | 组件6b 黄下划线标记条目名 |
| 带配图的长文 | 有图表 | 组件5 + 组件9 配图（图放相关段落之后，不铺满） | 组件6a 加粗图注数字 |

**统一约束**：一篇文章只用本主题这一套组件；黄下划线每段 1–3 处；红字全文 ≤ 4 处；章节 3–6 节，超过 6 节考虑合并。

---

## Markdown → 组件映射规则表

| Markdown | 组件 | 说明 |
|---|---|---|
| `# 标题` | 组件2 | 大标题，24px 字重 500，不要加粗到 700 |
| `## 标题` | 组件4 | 自动配汉字数字，按出现顺序 一/二/三…；标题前不要自己写"一、" |
| 开头 `> 引用` | 组件3 | 变成导语卡；卡内小标题取文章主题（栏目名 · 主题词） |
| 非开头 `> 引用` | 组件7 | 变成金句小结块 |
| 正文段落 | 组件5 内的 `<p>` | 15px/1.9/两端对齐，段间 16px |
| `**加粗**` | 组件6a | 深字加粗 `#1A1A1A` |
| `==关键词==` | 组件6b | 黄下划线 |
| `!!结论!!`（或作者标红的句子） | 组件6c | 红字，全文 ≤ 4 处 |
| `![说明](url)` | 组件9 | 有 alt 才加说明；不铺满 |
| `---` | 组件10 | 克制使用 |
| 末段"我是 XXX…" | 组件11 | 并入唯一署名块，不再单独保留原文段 |
| `[CTA/关注引导]` | 组件13 | 两行：主行黑、副行橙红 |
| 合规声明段 | 组件15 | 逐字保留，含括号的半角/全角都不动 |

**标记语言约定**：本主题把 `==……==` 渲染成**黄下划线**（组件 6b），不用浅底高亮——黄线是本主题的标记层语言，与卡片黄框、圆印章同源。

**编号规则**：章节编号用汉字（一/二/三/四/五/六），不用 01/02；超过 6 节时合并同级小节。汉字数字必须是白色，深色数字会让这枚印章变成"价格标签"。

---

## 这个主题的坑（都是实际排过的）

- **圆印章不要做成比条高**：圆一旦高过条（如 50 > 46），上下都溢出，条左端的方角被切成两个残角，看着像"没切干净"。圆 42 / 条 55.6 是验证过的比例。
- **条左端必须直角**：右端 26px 圆角 + 左端直角；四角全圆时，圆印章外侧会露出橙色月牙缺口。
- **圆压边 50%**：`margin-left:-21px`（圆宽的一半）。只挨着不压，视觉上变成"一颗球放在条旁边"。
- **汉字数字要补笔画**：默认字重的"一"只有参考的一半粗，像减号。用 `font-weight:900` + `-webkit-text-stroke:1.9px #FFFFFF`；被编辑器过滤时降级为细笔画，不影响阅读。
- **标题块 `padding-left:30px` 不能省**：圆伸出条外 21px，padding 小于 21 时圆会贴到屏幕边缘甚至被裁。
- **全篇没有渐变**：橙条、圆、卡片全纯色。加渐变会触发公众号 `darkmode-no-gradient` 弹窗。
- **合规声明不能改**：灰色那一段的括号是全/半角混用的原文（开头半角 `(`、结尾全角 `）`），照抄，不要"统一标点"。
