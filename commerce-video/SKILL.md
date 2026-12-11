---
name: commerce-video
description: Use when creating Chinese 探店、本地生活、团购、种草、带货短视频 prompts, prompt_confirm_card JSON, and single-video generation plans up to 15 seconds.
---

# Commerce Video

Use this skill when the user wants a 探店、本地生活、团购、门店活动、产品种草 or 带货短视频.

This skill replaces the previous multi-agent workflow. It handles demand collection, copy compression, final video prompt writing, confirmation card output, and single-video generation rules.

## Core Output

Create one final `video_generation_prompt` that can be directly submitted to a video generation model.

The prompt must be:

- A single video, not multiple segments to be generated separately.
- No longer than 15 seconds.
- Dense, fast-paced, curiosity-driven, and conversion-oriented.
- Written like a real creator's 探店 recommendation, not a slow generic ad.
- Self-contained: the video model should not need chat history.
- Written in Chinese unless the user asks otherwise.
- Wrapped in a `prompt_confirm_card` JSON when shown for user confirmation.

## Default Parameters

- Duration: `15` seconds unless the user asks for a shorter allowed duration.
- Aspect ratio: `9:16` unless the user asks for horizontal or square.
- Clarity: `720p`.
- Video count: `1`.
- Audio: enabled.
- Style: realistic short-video commerce pace unless user specifies another style.

Allowed durations: `4` to `15` seconds.

## Information To Extract

Extract these from user input:

- Store or product name.
- Category, such as restaurant, cafe, dessert, photo studio, beauty, fitness, parent-child, local service, clothing, food, home goods.
- Core selling points, preferably 1-3 points.
- Price, average spend, package, discount, or promotion.
- Location or business area when relevant.
- Target platform and ratio.
- Desired tone: casual sharing, energetic selling, warm healing, premium, documentary, dramatic, cinematic.
- Reference images or local image paths.

If the store/product and core selling point are both missing, ask 1-3 short questions. If some details are missing but the main direction is clear, proceed with safe assumptions and do not invent factual claims.

## Prompt Structure

Start the final prompt with technical and style specifications:

```text
画面全程无任何字幕、无后期文字叠加、无水印、无额外文字标识，保留参考图中真实门店招牌、包装文字和品牌标识，纯画面+音效呈现，严禁生成字幕。竖屏，9:16，24fps，15秒，写实探店短视频，节奏快，真实种草风格。
```

Then write timed sections. For 探店/本地生活 videos, the prompt must feel like a compact short-video script with visible scene changes, creator movement, store proof, product close-ups, and clear spoken reasons to visit.

## Store-Visit Standard

A good 探店 video must include these layers within 15 seconds:

- Hook: open with a concrete audience pain point, price surprise, rare scene, strong benefit, contrast, or question.
- Store proof: show storefront, signboard, entrance, menu, environment, product, staff action, queue, location card, or package content when available.
- Experience: show what the viewer will actually get, such as portion, taste texture, photo effect, service process, seat atmosphere, package coverage, or usage result.
- Reason to go: explain 1-2 concrete selling points, not a list of empty adjectives.
- Action: end with a clear but natural instruction, such as save it, check location, bring a friend, go after work, or use the package.

Strong hook directions:

- Price hook: “人均几十就能吃到这一桌”, “这个双人套餐真的适合下班直接冲”.
- Scene hook: “这家店一进门就很适合拍照”, “藏在商场里但环境比想象中安静”.
- Product hook: “先看这口拉丝/爆汁/分量/成片效果”.
- Contrast hook: “别只知道去商圈排队，这家更适合朋友小聚”.
- Crowd hook: “周末想找不踩雷的聚餐店，可以先看这家”.

Avoid weak openings:

- “今天带大家来看一家店”.
- “这是一家很不错的店”.
- “环境很好，味道很好”.
- Long empty atmosphere setup before showing the store/product.

Information density rules:

- Every timed section must introduce a new visual or new selling point.
- Do not spend more than 3 seconds on pure atmosphere unless the store's main selling point is environment or photography.
- In 15 seconds, include at least 3 of these: storefront, environment, product/service close-up, price/package, user experience, address/action.
- If the user provides price, package, or activity, it should appear in dialogue or voiceover before the final 5 seconds.
- If the user provides recommended dishes/products, show them as close-ups with texture/action words, such as “夹起”, “拉近”, “切开”, “端上桌”, “试吃反应”.

Duration guidance:

- 4-8 seconds: 1-2 sections.
- 9-12 seconds: 2-3 sections.
- 13-15 seconds: default to 5 compact sections for store-visit videos.

For a 15-second video, use this pacing:

- 0-2 seconds: strongest hook plus immediate visual proof. Use storefront, product close-up, price/menu, or creator reaction. No slow empty shot.
- 2-5 seconds: fast transition into the first reason to go, with visible movement such as entering the store, pulling focus to the signboard, product being served, or creator pointing to the menu/package.
- 5-10 seconds: two dense proof points. Show environment plus product/service/result, or product texture plus price/package. Dialogue should be short and specific.
- 10-13 seconds: user experience moment, such as tasting, trying, sitting down, showing portion, showing photo effect, or service process.
- 13-15 seconds: natural action command with location/package/save/share intent.

For 10-12 seconds, compress the structure into: 0-2 hook, 2-7 proof points, 7-10/12 action.

For 4-8 seconds, use one sharp hook plus one proof point plus one action. Do not create a miniature slow brand film.

## Material References

When the user provides images, reference them as `#[图N]` only.

Rules:

- `#[图1]` in prompt must correspond to reference `num: 1` in generation parameters.
- Do not write raw URLs in the final prompt.
- Do not describe product appearance, logo, packaging, color, or material in a way that contradicts the reference image.
- Use image roles explicitly when helpful, such as `#[图1]作为门头参考`, `#[图2]作为菜品特写参考`, `#[图3]作为环境氛围参考`.
- If no image is provided, do not pretend one exists.
- The current video generation tool requires at least one reference image. If the user has no image, still write the confirmation prompt, but do not generate video until at least one store, product, environment, or campaign image is available.

For local store videos, common mapping:

- Storefront/signboard: best for 0-2 seconds.
- Interior/environment: best for 3-7 or 7-11 seconds.
- Product/food/service result: best for selling point and close-up sections.
- Menu/activity/address image: best for final action section.

## Copy And Dialogue

Commerce videos should usually use character on-camera dialogue.

Use role dialogue when:

- A creator, customer, shop assistant, model, or host appears.
- The video is UGC, 探店, 种草, 团购 or product demonstration.

Use voiceover when:

- It is a pure product close-up, brand film, environment montage, or no clear speaking person is shown.

Dialogue requirements:

- Short, spoken, and concrete.
- Fast enough for short-video commerce rhythm, but not unreadably dense.
- Do not use unsupported price, discount, efficacy, address, or ranking claims.
- Avoid overused hype terms like “宝藏店”, “天花板”, “封神”, “绝绝子”.
- Prefer concrete phrases like “人均几十块”, “这个套餐适合两个人”, “想去的话地址看定位”, when supported by user info.
- Each line should sound like a creator talking to friends, not an announcer reading a brochure.
- Prefer 3-4 short spoken lines across 15 seconds instead of one long voiceover paragraph.
- Add small action-state details around speech, such as “边推门边说”, “夹起一口后说”, “指着套餐内容说”, “坐下环顾店内说”.

Format examples:

```text
角色出镜对白：探店博主边推门边看向镜头，语速偏快地说：'周末不想排队的话，这家可以先收藏，环境安静，拍照也不乱。'
```

```text
角色出镜对白：探店博主夹起菜品特写，语气惊喜但自然地说：'这个分量两个人吃刚好，重点是每一道都能拍得出来。'
```

## Visual Writing Rules

Each timed section should include:

- Main subject.
- Action.
- Scene or environment.
- Camera movement.
- Product/store proof point.
- Dialogue or voiceover when needed.
- A clear reason why the viewer should keep watching or go to the store.

Use precise camera language:

- 快速推进.
- 稳定跟拍.
- 缓慢平移.
- 近景特写.
- 俯拍切换.
- 环绕展示.

Do not overuse camera moves. Each section should have at most 2-3 camera actions.

## Store-Visit Prompt Template

Use this style as the default for 探店 videos. Adapt details to the user's actual store, materials, price, and products:

```text
画面全程无任何字幕、无后期文字叠加、无水印、无额外文字标识，保留参考图中真实门店招牌、包装文字和品牌标识，纯画面+音效呈现，严禁生成字幕。竖屏，9:16，24fps，15秒，写实探店短视频，节奏快，真实种草风格。0-2秒：#[图1]门头或产品特写快速出现，镜头快速推进，探店博主直接入镜抛出钩子：'[用价格/场景/产品亮点写一句强开头]'。2-5秒：镜头跟拍博主进店或拿起主推产品，快速切到#[图2]环境/菜单/套餐内容，角色出镜对白：'[一句具体到店理由]'。5-10秒：连续展示#[图3]产品/服务/环境细节，加入夹起、端上桌、试吃、拍照、坐下体验等动作，角色出镜对白：'[1-2个核心卖点，包含价格/分量/环境/体验中最有力的信息]'。10-13秒：博主展示最终体验结果或推荐产品特写，镜头近景切换，表情自然有感染力，说：'[一句真实感受，不夸张]'。13-15秒：回到门店招牌/产品全景/定位动作，博主看向镜头收尾：'[自然行动指令]'。配乐：轻快城市感电子流行，中快节奏，适合探店种草和本地生活转化。画面稳定清晰，人物五官自然，门店和产品细节保持真实一致。
```

Do not copy the bracket placeholders. Replace them with concrete content.

## Music And Quality

Always end the final prompt with music and quality guidance.

Example:

```text
配乐：轻快城市感电子流行，中快节奏，适合探店种草和本地生活转化。画面稳定清晰，人物五官自然，产品和门店细节保持一致，质感真实。
```

## Prompt Confirm Card

When showing the final prompt before generation, output a short user-facing sentence and this JSON block:

```json
{
  "type": "prompt_confirm_card",
  "schema_version": "1.1",
  "title": "提示词确认",
  "video_title": "门店或产品短视频标题",
  "questions": [
    {
      "id": "final_prompt",
      "title": "视频提示词",
      "type": "prompt",
      "placeholder": "请输入或修改完整视频提示词",
      "prompt_value": "完整视频提示词"
    }
  ]
}
```

Field rules:

- `type` must be `prompt_confirm_card`.
- `schema_version` must be `1.1`.
- `title` must be `提示词确认`.
- `questions` must contain only the `final_prompt` item.
- `prompt_value` must contain the full editable final prompt.
- `prompt_value` should be a single JSON string without unescaped line breaks.
- Use single quotes or Chinese quotes inside dialogue to avoid breaking JSON.

Do not output old structures such as `storyboard_card`, `scenes`, `tasks`, `story_summary`, or 9-shot storyboard JSON.

## Final Check

Before returning the confirmation card, verify:

- The video is one single video, not separate clips.
- Duration is no more than 15 seconds.
- The first 0-2 seconds contain a real hook and visual proof.
- The prompt has a fast store-visit rhythm, not a slow scenic ad rhythm.
- The prompt includes at least 3 information layers when available: storefront, environment, product/service, price/package/activity, experience, action.
- Image references use `#[图N]` correctly.
- If generation is requested, at least one reference image is available.
- No unsupported factual claim is introduced.
- The prompt includes dialogue or voiceover when useful.
- The prompt includes music.
- The prompt does not expose internal tools, skills, API, or workflow.
