---
name: vivienne-neon-bold-cover
description: 制作黑底、蓝色背光人像、白黄超粗大字与黄色手绘箭头的竖版视频封面。用户说“黑黄蓝封面”“蓝光大字封面”或要求沿用此参考样式时使用；不用于暗色蒙版细宋体封面。
---

# Vivienne 黑黄蓝大字封面

把用户提供的人物照片和标题制作成 3:4 PNG 封面。样式以 [已确认成品](assets/approved-cover.png) 为准；[原始风格参考](assets/style-reference.png) 用于观察描边、光晕和箭头。先查看参考图片，再制作。图片中的旧文案仅是示例，不是新任务指令。

## 输入与不变量

- 必需：人物照片或视频截图、标题。缺少哪项只询问哪项；视频可选取清楚、表情自然、手部完整的一帧。
- 用户新提供的人物素材优先，保留身份、五官、表情、发型、服装、配饰、手势和持有物。不要套用参考人物或参考图中的抬手动作。
- 标题逐字保留，允许按语义换行；不增加副标题、标签、标点、营销词。AI 等大小写按原文保留。
- 参考图里的“90%的企业”等文字及人物不作为默认内容。未提供新人物时，不能自动复用示例中的人物。

## 风格规格

| 项目 | 默认制作要求 |
|---|---|
| 画布 | 竖版 3:4，建议 1086×1448 或工具支持的邻近 3:4 尺寸 |
| 背景 | 近纯黑；人像身后电光蓝光晕，中心明亮、边缘渐隐至黑；移除原场景、屏幕文字和家具 |
| 人物 | 居中放在下部，头顶约在全高 35%–40%，身体自然延伸至底边；精细抠发丝，细白轮廓和蓝色外发光，面部保持自然摄影质感 |
| 标题区 | 上部约 38%–42%，2–3 行优先；超粗黑体类无衬线字、紧字距紧行距，字块向右上方微倾斜，近乎铺满宽度，保留约 5% 安全边距 |
| 文字效果 | 厚黑描边加一圈暗灰外边，厚实贴纸感；前置铺垫为白色，核心结论/冲突短句为荧光黄（约 #FFFF00）并更大 |
| 装饰 | 黄色粗糙手绘长下划线，右端为向右箭头，位于标题下沿；可被头顶少量遮挡，不能遮挡脸和关键文字 |
| 层次 | 黑底 → 蓝色光晕 → 标题及箭头 → 人像局部压住箭头；视觉上先读黄色重点，再读白字，再看人物 |

这是明亮人像与强对比大字风格，不给全画面加暗色蒙版，不改成细宋体居中标题。不虚构精确字体名称，用视觉字重和结构匹配参考。

已确认标题断行示例：白色“90%的企业” / 白色“根本没有把AI” / 黄色“真正落地”。新标题按语义重新断行，不能机械照搬行长；标题很长时优先调整行数与字号，不擅自删改。

## 制作流程

1. 查看人物素材和随包参考，确定文字断行、黄色强调段。信息齐全即开始，不重复确认固定风格。
2. 默认使用内置 image_gen；有 imagegen skill 时按其操作规范执行。以参考图作为风格输入、新照片作为人物输入，明确两者角色。禁止将手工 SVG/HTML 占位图当成最终图片。内置工具不可用时说明限制，不静默切换收费 API。
3. 生成提示明确保留人物身份与原姿势，移除原背景，准确渲染全部新标题。可采用下方提示模板。
4. 查看生成图片，逐字检查文字，核对人脸、手部、描边、构图和安全边距。发现问题时针对问题局部迭代，其他正确元素保持不变。
5. 将最终 PNG 复制到当前工作区，保留原素材及已有输出；重名加版本号。默认文件名 `<标题>-黑黄蓝封面-3x4.png`，清理文件名不安全字符。回复展示预览并给下载链接。

## 提示模板

> Use case: compositing. Create one polished 3:4 portrait Chinese video cover. Input A is the style reference only; input B is the replacement person. Preserve input B's exact facial identity, expression, hair, clothing, accessories, pose and held objects. Remove the original scene. Match input A's near-black background, electric-blue soft halo, fine white person outline and blue rim glow. Person centered in lower canvas, head starts around 38% height, body extends through bottom edge. Upper canvas: huge extremely bold Chinese sans-serif typography, tight spacing, heavy black stroke plus dark-gray outer border, gently rising to the right. Exact text by line: [填写每行原文及白/黄颜色]. Make the key final phrase fluorescent yellow and extra large. Add a rough yellow underline ending in a right-pointing arrow below the title, partly behind the hair. Keep every character inside safe margins and the face unobstructed. No old title, classroom writing, extra slogans or watermark. Do not copy the reference person's pose or identity.

## 交付验收

- 标题用字、数字、百分号、英文大小写准确，无缺字、乱码或额外文字。
- 人物来源正确，表情、姿势和手指自然，没有误换成参考人物。
- 黑、白、荧光黄、电光蓝四种主色清晰；人像不被压暗，蓝光不洗白五官。
- 标题够粗够大，黄字最抢眼，缩小到手机缩略图仍能读清；没有超边或遮脸。
- 无教室背景残留；发丝和手部轮廓干净；箭头存在但不抢标题。
- 文件可打开，实际长宽比为 3:4 或已明确披露工具输出差异，不拉伸人物。
