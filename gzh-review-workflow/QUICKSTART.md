# 换电脑部署 · 一页速查

目标：在另一台电脑上，把「公众号稿件三审流转」这套多维表格流程从零装起来。
全程 4 条命令，大约 3 分钟。装完你自己当三位审核人就能跑通一遍。

---

## 第 0 步 · 把包弄过去

三种方式选一种：

```bash
# A. 压缩包（推荐，桌面已有 gzh-review-workflow.zip）
#    用微信/飞书/AirDrop/U 盘把 zip 传到对方电脑，然后解压到技能目录：
unzip gzh-review-workflow.zip -d ~/.workbuddy/skills/

# B. 同一局域网直传
scp -r gzh-review-workflow 对方用户名@对方IP:~/.workbuddy/skills/

# C. 不想放技能目录也行，随便放桌面
#    ~/.workbuddy/skills/ 只是让 WorkBuddy 能自动识别，纯粹跑脚本不需要
```

解压后应该看到 6 个文件：

```
gzh-review-workflow/
├── setup.sh            ← 一键部署（就是你要跑的那个）
├── deploy.py           ← 真正的部署逻辑
├── SKILL.md            ← 详细说明
├── QUICKSTART.md       ← 本文件
└── schema/
    ├── fields.json     ← 28 个字段定义
    └── workflows.json  ← 4 条流程模板
```

---

## 第 1 步 · 自检

```bash
cd ~/.workbuddy/skills/gzh-review-workflow
chmod +x setup.sh
./setup.sh --check
```

它会检查四件事，缺什么直接告诉你缺什么：

| 检查项 | 不通时怎么办 |
|---|---|
| python3 ≥ 3.8 | macOS 跑 `xcode-select --install`；其他系统装任意 3.8+ |
| lark-cli 在不在 | 装 WorkBuddy 的飞书连接器；或 `npm i -g @larksuite/cli` |
| 飞书登录态 | `lark-cli auth login`（登录态不能从另一台机器带过来） |
| 包内文件齐不齐 | 压缩包没解全，重解一次 |

**关键**：必须用**用户身份**登录，不能用机器人身份。机器人建不了 Base。

---

## 第 2 步 · 部署

**新建一个干净的台账**（大多数情况用这个）：

```bash
./setup.sh --name "公众号稿件审核台账"
```

**装进已有的 Base**：

```bash
./setup.sh --base-token YOUR_RESOURCE_ID
```

token 就是 Base 链接里 `base/` 后面那串：
`https://xxx.feishu.cn/base/`**`YOUR_RESOURCE_ID`**

跑完会打印：Base 链接、表名、4 条流程的 workflow_id。
4 条流程自动创建并**自动启用**，不需要去后台点开关。

想先看它要做什么、不真写：`./setup.sh --name 测试 --check` 之后手动加 `--dry-run` 跑 `deploy.py`。

---

## 第 3 步 · 装完必须做的两件事

脚本建不了这两样，得你手动：

**① 填人**
打开表格，把三位审核人的飞书账号填进「一审人 / 二审人 / 三审人」三列。
只是自己试跑的话，三列都填你自己。

**② 开权限**
右上角「分享」→ 改成**组织内可编辑**。

> 这一步是实测踩过的坑：权限没开，审核人在卡片上点「通过」一点反应都没有，
> 而且不报错，最难排查。**按钮无效九成是表格本身没权限。**

---

## 第 4 步 · 验证（别跳过）

新增一行测试稿件，标题随便写，三列都填自己，然后：

1. 等几秒，飞书里应该收到一张卡片，按钮有「通过 / 需修改 / 不通过」
2. 表格里「当前状态」自动变「审核中」，「当前环节」自动变「待一审」，稿号自动生成 `GW-日期-序号`
3. 点卡片上的「通过」
4. 刷新表格 → 「当前环节」变「待二审」
5. 再点两次通过 → 走到「待发布」
6. 填上「成品链接（公众号）」→ 「当前状态」变「已发布」，「实际发布时间」自动打点，「审核用时（小时）」算出数字

六步都对，说明整套流程通了。

---

## 报错对照表

| 报错 | 原因 | 怎么办 |
|---|---|---|
| `lark-cli: command not found` | 没装或不在 PATH | 用 `./setup.sh` 跑，它会自己找常见位置 |
| 鉴权失败 / `99991663` | 登录态过期 | `lark-cli auth login` |
| `permission denied` / `1254xxx` | 账号没有多维表格权限 | 找管理员开 `bitable:app` |
| `Unsupported path format: "fldXXX"` | 用了旧版模板 | 别改 `schema/workflows.json` 里的 `$.步骤id.@字段名` 写法 |
| 卡片收不到 | 三列没人 / 人填成了文本 | 那三列是「人员」类型，要选飞书账号，不能手打名字 |
| 点了「通过」没反应 | Base 没开权限 | 分享 → 组织内可编辑 |
| 流程建了但不触发 | 流程被停用 | `lark-cli base +workflow-enable --base-token XX --workflow-id YY` |

---

## 为什么不能直接拷流程 JSON

流程里引用字段用的是 `$.步骤id.字段id`，而**每建一个 Base，字段 id 全是新的**。
所以 `schema/workflows.json` 里写的是字段**名字**（`@稿件标题`），
`deploy.py` 的流程是：建表 → 回读真实字段 id → 替换模板 → 建流程。

这一步是跨企业、跨 Base 能装成功的唯一可靠做法。改动模板时守住这个约定。
