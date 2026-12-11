---
name: find-douyin-creators
description: Research, verify, classify, and prioritize Douyin creators or merchant-channel partners for product promotion, then produce a source-backed outreach list with recent activity, public business contacts, personalized angles, and short messages. Use when the user asks to 找抖音达人、筛选达人、达人清单、核验达人是否活跃、寻找公开微信/商务联系方式、按画像或建联切入点分类，或为达人合作生成 Excel/CSV 表格。
---

# Find Douyin Creators

Find reachable partners whose audience or customer relationships match the product. Optimize for likely cooperation and attributable sales, not follower count alone.

## Load the right references

- Read [references/product-profile.md](references/product-profile.md) when the product is 橙星梦工厂 or the user has not supplied a newer positioning brief.
- Read [references/scoring-and-schema.md](references/scoring-and-schema.md) before scoring candidates or building a table.
- Read [references/outreach-playbook.md](references/outreach-playbook.md) when writing contact angles, private messages, WeChat requests, follow-ups, or a Brief.

## Workflow

### 1. Establish the campaign brief

Capture or infer only what is safe:

- Product, target buyer, problem solved, price, commission, free-trial offer, geographic scope, desired count, budget, and excluded creator types.
- If the user provides a product page, inspect it before searching.
- If information is missing, use the defaults in `product-profile.md` only for 橙星梦工厂. Otherwise state assumptions and continue unless the missing choice would materially change the search.

Translate the brief into:

- 3–6 priority partner archetypes.
- Explicit exclusion rules.
- A cooperation hypothesis for each archetype.
- Minimum evidence needed for inclusion.

### 2. Build a diversified candidate pool

Search broadly, then narrow. Use current web research and, when useful, the signed-in in-app browser.

Prefer these evidence sources in order:

1. The creator's current Douyin profile and recent works.
2. A creator analytics page that shows account ID, follower count, recent publishing frequency, and bio.
3. The creator's official website, verified company page, or other public profile.
4. Search-result snippets only as provisional evidence.

Use several query patterns per archetype, such as account name/industry plus `抖音号`, `最新作品`, `商务微信`, `合作V`, `探店合作`, `店主`, or `主理人`.

Do not fill the quota with near-duplicates. Balance the list across archetypes, industries, cities, and follower bands.

### 3. Verify every candidate

For each row, verify:

- Account name and Douyin ID or a direct profile/search entry.
- Current role and why the creator has access to the target buyer.
- Latest visible publishing date or a recent-post count.
- Follower count when publicly available.
- Public business contact and the exact source wording.
- Existing monetization model and likely conflict.
- A source URL supporting the row.

Apply these hard rules:

- Treat activity within 30 days as preferred. Record the exact date or source statistic.
- If activity cannot be verified, write `待主页复核`; never label the account active.
- Put accounts inactive for more than 30 days, very large accounts, direct competitors, and mature course sellers in an observation tier unless the channel value is exceptional.
- Never invent a WeChat ID. A phone number or `联系号` is not WeChat unless the public source explicitly says `微信`, `V`, `加V`, or equivalent.
- Preserve the contact source and label its confidence: `明确公开微信`, `公开联系号/属性待确认`, `邮箱`, `官网入口`, `仅平台私信`, or `未公开`.
- Use only public business contact information. Do not collect or infer private personal data.

### 4. Score and tier

Use the rubric in `scoring-and-schema.md`. Favor:

- Real access to merchants over broad consumer reach.
- Recent activity over historical popularity.
- Low monetization conflict and low cooperation friction.
- A public business contact over uncertain scraped data.
- A concrete first-case opportunity over generic audience overlap.

Keep high-risk candidates visible in an observation tier instead of silently mixing them into the priority list.

### 5. Create a type-specific outreach angle

Do not reuse one pitch for all candidates. For each candidate, write:

- Why this person specifically.
- What value can be delivered before asking them to sell.
- The smallest credible first test.
- The recommended commercial structure.
- One short first sentence.

Lead with a free, concrete case for store owners. Lead with delivery efficiency for photographers, editors, and agencies. Lead with merchant referrals for local-life creators. Lead with a real test for AI-tool reviewers. Lead with a customer-benefit package for merchant SaaS, equipment, or supply-chain partners.

### 6. Deliver a usable artifact

When the user asks for a table or more than 10 candidates, use the spreadsheet skill and create an `.xlsx` workbook. Include:

- An execution dashboard.
- The full candidate list.
- Type-specific cooperation strategy.
- Short outreach and follow-up scripts.
- A source URL in every researched row.

Use the column schema in `scoring-and-schema.md`. Freeze headers, enable readable filtering, wrap long text, and visually distinguish priority, observation, and contact-confidence states.

Before delivery:

- Confirm the requested candidate count.
- Check for duplicate accounts and duplicate contacts.
- Scan for missing source URLs.
- Verify formulas and render every sheet for visual QA.
- State how many contacts are explicitly public WeChat IDs, how many are other public contact routes, and how many require activity re-verification.

## Boundaries

- Research and prepare outreach by default. Do not send messages or add contacts unless the user explicitly requests it and the available interface supports the action.
- Do not bypass platform frequency limits, anti-spam systems, login restrictions, or captchas.
- Do not represent an unverified account, company identity, or case result as official.
- Do not promise conversions, traffic, or revenue that has not been measured.
