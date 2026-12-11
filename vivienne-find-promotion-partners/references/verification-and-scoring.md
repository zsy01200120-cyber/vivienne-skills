# Verification and scoring

## Source hierarchy

Prefer evidence in this order:

1. Current platform profile and recent works.
2. Official website, verified company page, or official contact page.
3. Credible creator analytics page showing ID, bio, followers, and recent activity.
4. Current search-result snippet linking to the underlying page.
5. Aggregator/contact directory only as a discovery lead, never sole proof for A tier.

Record the verification date. Use two sources when identity, contact ownership, or activity is ambiguous.

## Hard evidence rules

- `近30天活跃`: exact latest date within 30 days or a source showing recent 7/30-day works.
- `待主页复核`: activity not visible or only an old crawl is available.
- `明确公开微信`: source explicitly says 微信, 商务微信, V, 加V, or shows a labeled WeChat QR.
- `公开联系号/属性待确认`: public phone/ID exists but is not labeled WeChat.
- `官网入口`: official form, customer-service account, switchboard, or contact page.
- `仅平台私信`: profile explicitly accepts business messages but no external contact is public.
- Never copy a phone number into a WeChat field without explicit evidence.
- Preserve the exact source wording and URL.

## 100-point rubric

| Dimension | Weight | High-score evidence |
|---|---:|---|
| Target-buyer access | 25 | Serves, operates, or repeatedly influences the buyer |
| Recent activity | 15 | Multiple relevant posts/updates within 30 days |
| Cooperation signal | 15 | Business contact, collaboration language, manageable size, pilot openness |
| Offer/content fit | 15 | Product can be shown naturally in their existing work |
| Public reachability | 15 | Explicit business WeChat/phone/email or responsible-person route |
| Monetization compatibility | 10 | No strong competing offer or high-cost business conflict |
| Evidence confidence | 5 | Current primary/official sources support identity and claims |

Tiers:

- A: 80–100 and no hard-rule violation.
- B: 65–79, or one material item needs contact-day confirmation.
- C/观察: below 65, inactive, direct competitor, large/high-friction, or weak evidence.

An A candidate must have verifiable buyer access, current activity (for individual creators), a public contact route, and at least one current credible source.

## Normalized candidate fields

Use these fields in the audit JSON and map them to Chinese workbook headers:

- `name`
- `platform`
- `profile_or_id`
- `partner_type`
- `audience_access_evidence`
- `resource_size`
- `recent_activity_evidence`
- `activity_status`
- `contact`
- `contact_confidence`
- `contact_evidence`
- `monetization_conflict`
- `score`
- `priority`
- `why_fit`
- `first_message`
- `second_message`
- `pilot`
- `commercial_model`
- `risk_check`
- `source_url`
- `verified_at`

## Quality checks

- Delivered count equals the requested count, or the shortfall is explicit.
- No duplicate name + platform pair and no duplicated contact masquerading as separate people.
- Every row has a source URL and verification date.
- Every activity conclusion has evidence.
- Every explicit WeChat has explicit public evidence.
- A tier contains no `待主页复核`, inactive account, direct competitor, or platform-private-message-only candidate unless documented as an institution with a valid official route.
- Personalized messages include at least one candidate-specific noun: city, industry, service, account topic, customer type, or recent content.
