---
name: vivienne-find-promotion-partners
description: Research, verify, score, and prioritize real creators, influencers, merchant service providers, channel partners, and niche operators for promoting a user-supplied product to a defined audience, then create a source-backed outreach workbook with recent activity, public business contacts, personalized first messages, follow-ups, and pilot structures. Use when the user asks to 找达人、找带货达人、达人清单、推广合作名单、渠道合作伙伴、公开微信/商务联系方式、达人画像、建联话术、批量筛选KOL/KOC、influencer research, creator outreach, or partner prospecting on Douyin, Xiaohongshu, WeChat Channels, Bilibili, Kuaishou, or other public platforms.
---

# Find Promotion Partners

Turn a product and target-audience brief into a verified, actionable partner list. Optimize for buyer access, willingness to test, and reachable business contact—not follower count alone.

## Required references

- Read [references/intake-and-archetypes.md](references/intake-and-archetypes.md) before defining the search.
- Read [references/verification-and-scoring.md](references/verification-and-scoring.md) before accepting or scoring candidates.
- Read [references/outreach-and-workbook.md](references/outreach-and-workbook.md) before writing messages or creating the deliverable.

## Workflow

### 1. Build the campaign brief

Extract from the user:

- Product name, product page, category, price, trial, commission, and proof assets.
- Target buyer, their pain, buying trigger, industry, location, and platform.
- Requested candidate count, budget/acceptable account size, and excluded partner types.
- Preferred contact routes and what counts as success for the first test.

Inspect supplied product pages and files. Make low-risk assumptions only; ask a question only when the missing choice would materially change the pool.

Translate the brief into:

- One buyer statement.
- Three to six partner archetypes.
- A cooperation hypothesis and smallest credible pilot for each archetype.
- Hard exclusions and evidence requirements.

### 2. Search a diversified pool

Use current internet research. If a platform needs a signed-in session and the in-app browser is available, use it within the user's authorized session. Never bypass login controls, captchas, rate limits, or anti-spam systems.

Search more candidates than requested, then narrow. Vary queries by:

- Product problem + audience role.
- Platform + industry + city + `商务合作`, `微信`, `合作V`, `探店`, `主理人`, `店主`, `服务商`, `代运营`, `SaaS`, or `渠道`.
- Candidate name + account ID + latest work + official contact.

Balance individual creators with partner types that genuinely reach the buyer. Do not silently replace a creator-only request with institutions; show the type allocation explicitly.

### 3. Verify every accepted row

Use the source order and hard rules in `verification-and-scoring.md`.

For each candidate capture:

- Exact public name, platform, ID/profile, role, follower or merchant-resource signal.
- Buyer-access evidence, recent activity evidence, current monetization, and conflict risk.
- Public business contact, exact source wording, contact-confidence label, source URL, and verification date.
- Why this candidate specifically fits the campaign.

Never invent, infer, or upgrade evidence. A phone number is not WeChat unless the source explicitly says it is WeChat/V/加V. If recent activity is not verifiable, write `待主页复核`; do not call the account active.

### 4. Score and tier

Apply the 100-point rubric in `verification-and-scoring.md`.

- Put strong, directly reachable candidates in A.
- Put conditional or partially verified candidates in B.
- Put large, conflicted, inactive, competitor, or weak-evidence candidates in C/观察.

Do not fill A with provisional candidates to meet a quota. If verified supply is insufficient, deliver the verified count and a clearly separated observation pool.

### 5. Design candidate-specific outreach

For each row write:

- A specific reason for contacting this candidate.
- A short first message tied to their city, industry, content, customer base, or current service.
- A second message only for after they reply.
- The smallest pilot and recommended commercial structure.
- A risk or contact-day check.

Do not lead with a long product introduction, full feature list, price, and commission in one message. First ask for one low-friction action: view one relevant case, introduce the responsible person, or offer one to three real customers for a free pilot.

### 6. Audit the candidate data

Before workbook creation, save the normalized rows to a temporary JSON array using the field names documented in `scripts/audit_candidates.py`, then run:

```bash
python scripts/audit_candidates.py /path/to/candidates.json --expected-count N
```

Fix duplicate names, missing source URLs, missing messages, and invalid A-tier evidence. Do not deliver a workbook that fails the audit unless the user explicitly accepts the documented limitation.

### 7. Create the deliverable

For more than ten candidates or whenever the user asks for a table, use the spreadsheet skill and create an `.xlsx` workbook. Include:

1. Campaign brief and partner-type allocation.
2. Execution dashboard with formulas.
3. Full candidate list with one or more source URLs per row.
4. Personalized first and second messages.
5. Outreach SOP, follow-up cadence, common objections, and response handling.
6. Screening criteria and contact-day verification checklist.
7. Editable status, first-contact date, response, objection, and next-step columns.

Freeze headers, enable filters, wrap long text, add status validation, and visually distinguish priority and contact confidence. Verify key formulas, scan formula errors, and render every sheet before export.

Report in the final response:

- Requested count and delivered count.
- A/B/C distribution.
- Explicit public WeChat count, other public contact count, private-message-only count, and activity-recheck count.
- The first recommended contact batch.
- One standalone link to the final workbook.

## Boundaries

- Use only public business information. Do not collect private personal data.
- Research and prepare outreach by default. Do not send messages, add contacts, or impersonate the user's company unless explicitly requested and supported by the interface.
- Do not evade platform messaging limits or automate spam.
- Do not promise sales, traffic, or revenue without measured evidence.
- Cite researched claims and preserve source URLs inside the workbook.
