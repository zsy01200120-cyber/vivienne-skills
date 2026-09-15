# 数据契约与持久化

## 产品档案目录

```text
<product-id>/
  product.yaml
  sources.jsonl
  daily.csv
  users.csv
  orders.csv
  events.csv
  actions.md
  corrections.jsonl
  reports/YYYY-MM-DD_<period>_v1.md
```

按需创建有数据的表，不建立空白占位表。CSV 使用 UTF-8，ID 按文本导入。JSONL 每行一个记录。日期使用配置时区；跨时区来源保留原始时间与归一化时间。

## 核心字段

| 文件 | 必需或按数据可得保存的字段 |
|---|---|
| sources | source_id, 文件路径, sheet/module, 行或位置, 导入时间, 覆盖起止时间, 筛选条件, 完整性, 文件指纹（可得时） |
| daily | product_id, date, metric, value, unit, definition_version, source_id, status(observed/proxy/derived/missing/conflict), numerator, denominator, cohort_date, window |
| users | canonical_user_id, original_id, id_namespace, registered_at, registration_platform, acquisition_channel, campaign_id, source_id, registration_evidence |
| orders | order_id, canonical_user_id, original_uid, created_at, paid_at, order_type, payment_status, amount_minor, currency, refund_minor, order_platform, payment_method, source_id |
| events | event_id（可得时）, canonical_user_id, event_name, event_time, success, campaign_id, source_id |
| corrections | timestamp, target_record, previous_value, new_value, reason, source_id, affected_reports |

所有缺失来源用 unknown，不推断成 direct 或自然流量。金额按币种分开，汇率未指定不得直接求和。无法确认全量时标明 partial，不能把未见记录作为不存在。

订单重复快照以可证实的最新状态更新，保留历史；同一键内容矛盾但无顺序依据时标记冲突。汇总行与对应明细是两种证据，不能相加。注册代理与真实注册记录匹配后合并，避免双计。

## 指标定义记录

每个需要长期比较的指标记录：名称、业务定义、事件、去重键、来源、时间字段、排除条件、分子、分母、观察窗口、版本和生效日期。

- 注册队列付费率：队列中在约定窗口内真实付费的独立用户／该注册队列用户。金额为零的赠送不算付费。
- D1 留存：D 日队列里在 D+1 日发生所定义行为的独立用户／D 日队列用户。区分访问留存与核心行为留存。
- 渠道获客成本：该渠道约定成本／可归因的新增用户；付费获客成本以去重首次付费用户为分母。分母为零时记不适用，不输出0成本。
- 真实收入、退款、净收入分别展示；无成本、毛利或完整回收窗口时不判断盈利或长期回报。

优先做确定性身份匹配。ID 体系不同需映射表或经授权可用的共同标识；手机号只在本地必要时匹配，注意缺失、脱敏与一人多号。未匹配保留原始 ID 和原因。

## 数据缺口排序

先请求会改变当前决策的字段，并说明用途。例如：需要 paid_at、uid、order_type、platform，才能区分本期新客支付与旧客、赠卡及跨端订单。不要一次索要所有可能的埋点。
