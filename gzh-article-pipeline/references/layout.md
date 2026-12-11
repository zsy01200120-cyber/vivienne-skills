# 排版：Markdown → 公众号 HTML

用 `wechat-article-html-converter`（专家包 `gzh-publish-team` 自带）把正文转成可直接粘进公众号编辑器的 HTML。
**它不是可选装饰**——手写 div 排版粘进公众号会掉样式，这套模板是踩过坑换来的。

## 1. 先选风格，别替用户定

把风格总览图给用户看（`assets/styles/styles-overview.png`），让用户回序号，再映射成 `--style`：

| 序号 | 风格 | `--style` | 适合 |
|---|---|---|---|
| 1 | 基准·无装饰 | `base` | 默认最稳 |
| 2 | 简约竖线引用 | `A` | 绝大多数号通用 |
| 3 | 渐变背景卡片 | `B` | 教程/活动 |
| 4 | 居中分割线 | `C` | 情感/故事 |
| 5 | 圆形序号徽章 | `D` | 清单/步骤 |
| 6 | 左侧色块胶囊标签 | `E` | 科技/极简 |
| 7 | 杂志大标题对比色 | `F` | **观点/干货爆款（本号定稿风格）** |

这家号的文章默认走 **F**：墨黑大标题压住版面，朱红只做点睛，跟信息图的视觉语言是一套。

## 2. 调用

```bash
SKILL=/path/to/home/.workbuddy/plugins/cache/experts/gzh-publish-team/1.0.0/skills/wechat-article-html-converter
python3 $SKILL/scripts/build_wechat_html.py \
  --template $SKILL/assets/wechat-template-reference.html \
  --source 改写-2026-11-26.md.cleaned \
  --style F \
  --output 内容.html \
  --title "最终标题"
```

- `--source` 吃**纯正文**：先把附录（标题方案、去AI味说明）、`---` 之后的内容删掉，另存 `.cleaned`。
- `--title` 决定 `<title>`，同时是公众号草稿箱的标题。
- 配色/布局先给用户看一遍再定，A/B/D/F 各出一版放着让用户挑（这次就是看了 A 之后换的 F）。
- 要插图时加 `--image <图片路径>`，一张一个参数，**顺序就是正文 `[图片]` 占位符的顺序**。不插图就完全不用这个参数——纯文字排版照样成立。

## 3. 四条硬性规则（违反必掉样式）

1. **正文一律 `<p>`，禁止 `<div>`** —— 微信会忽略 div 上的 font-size/color，引用块也必须是 `<p class="ink-quote">`。
2. **白字写 `rgb(255, 255, 255)`**，不能写 `#ffffff` 或 `#fff` —— cssutils 内联会归一化成 `#fff`，微信对 `#fff` 有坑，黑底白字会渲染成不可见的黑。
3. **装饰元素用真实 `<i>`，禁用 `::before`/`::after`** —— 内联时伪元素被跳过，分割线/序号徽章会整块消失。空 `<i>` 里要放 `&nbsp;` 且 `font-size: 0`。
4. **`line-height: 2.0` 显式写在 `p` / `.lead` / `.ink-quote` 上** —— 不写死，导入后行距会挤。

## 4. 文字优先，图是后话

- 这篇文章的成品是**纯文字排版**：标题、小节、正文、引文块，一个 `[图片]` 占位都不留。
- 正文段落靠 `<h1>` 小节切分，不要靠图片分割版面。一个论点说完直接进下一节。
- 以后要插图，位置在「一个论点收尾处」，不要连排两张；图宽按 1280 设计、图底纯白、图上最小字号 ≥18px（手机端会缩到 1/3，13px 实测糊成一团）。
- 这类配图已从本技能包剥离，需要时单独做。
