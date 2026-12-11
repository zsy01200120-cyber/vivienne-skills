#!/usr/bin/env bash
# 公众号稿件三审流转 · 一键部署（换机器专用）
#
#   ./setup.sh                  自检 + 新建一个台账并装好
#   ./setup.sh --check          只自检，不写任何东西
#   ./setup.sh --base-token XX  装进已有的 Base
#   ./setup.sh --name "我的台账" 指定新 Base 的名字
#
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_NAME="公众号稿件审核台账"
BASE_TOKEN=""
CHECK_ONLY=0

while [ $# -gt 0 ]; do
  case "$1" in
    --check)      CHECK_ONLY=1; shift ;;
    --base-token) BASE_TOKEN="${2:-}"; shift 2 ;;
    --name)       BASE_NAME="${2:-}"; shift 2 ;;
    -h|--help)    sed -n '2,9p' "$0"; exit 0 ;;
    *) echo "未知参数：$1（用 --help 看用法）"; exit 1 ;;
  esac
done

ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
step() { printf '\n\033[1m── %s ──\033[0m\n' "$*"; }

FAIL=0

# ---------- 1. python3 ----------
step "1/3 运行环境"
if command -v python3 >/dev/null 2>&1; then
  PYV=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null)
  PYMAJ=$(python3 -c 'import sys;print(sys.version_info[0])' 2>/dev/null)
  PYMIN=$(python3 -c 'import sys;print(sys.version_info[1])' 2>/dev/null)
  if [ "${PYMAJ:-0}" -ge 3 ] && [ "${PYMIN:-0}" -ge 8 ]; then
    ok "python3 $PYV"
  else
    bad "python3 $PYV 太旧，需要 3.8+"
    FAIL=1
  fi
else
  bad "没有 python3"
  warn "macOS: xcode-select --install   /   其他: 装 3.8+ 任意版本"
  FAIL=1
fi

# ---------- 2. lark-cli ----------
step "2/3 飞书命令行"
LARK=""
for c in \
  "$(command -v lark-cli 2>/dev/null || true)" \
  "$HOME/.workbuddy/binaries/node/cli-connector-packages/bin/lark-cli" \
  "/opt/homebrew/bin/lark-cli" \
  "/usr/local/bin/lark-cli"
do
  if [ -n "$c" ] && [ -x "$c" ]; then LARK="$c"; break; fi
done

if [ -n "$LARK" ]; then
  ok "lark-cli $( "$LARK" --version 2>/dev/null | head -1 | awk '{print $NF}' )  →  $LARK"
  export LARK_CLI="$LARK"
  # 登录态：user 身份可用才行，bot 身份建不了 Base
  STATUS=$("$LARK" auth status 2>/dev/null)
  if printf '%s' "$STATUS" | grep -q '"user"'; then
    if printf '%s' "$STATUS" | grep -A3 '"user"' | grep -q '"status": *"ready"'; then
      ok "飞书已登录（用户身份）"
    elif printf '%s' "$STATUS" | grep -A3 '"user"' | grep -q '"needs_refresh"'; then
      warn "登录态需刷新，首次调用会自动刷新；若报鉴权错就跑 $LARK auth login"
    else
      bad "用户身份不可用 → 跑 $LARK auth login"
      FAIL=1
    fi
  else
    bad "从未登录 → 跑 $LARK auth login"
    FAIL=1
  fi
else
  bad "找不到 lark-cli"
  warn "先装 WorkBuddy 的飞书连接器，或：npm i -g @larksuite/cli && lark-cli auth login"
  FAIL=1
fi

# ---------- 3. 部署包自身完整性 ----------
step "3/3 部署包完整性"
for f in deploy.py schema/fields.json schema/workflows.json; do
  if [ -f "$HERE/$f" ]; then ok "$f"; else bad "缺 $f — 压缩包没解全"; FAIL=1; fi
done
if python3 -c "import json;json.load(open('$HERE/schema/fields.json'))" 2>/dev/null \
   && python3 -c "import json;json.load(open('$HERE/schema/workflows.json'))" 2>/dev/null; then
  N=$(python3 -c "import json;print(len(json.load(open('$HERE/schema/fields.json'))))")
  W=$(python3 -c "import json;print(len(json.load(open('$HERE/schema/workflows.json'))))")
  ok "模板可解析：$N 个字段 / $W 条流程"
else
  bad "schema 文件损坏"; FAIL=1
fi

if [ "$FAIL" -ne 0 ]; then
  printf '\n\033[31m自检未通过，先按上面的提示修好再跑。\033[0m\n'
  exit 1
fi

if [ "$CHECK_ONLY" -eq 1 ]; then
  printf '\n\033[32m自检通过。去掉 --check 就会开始部署。\033[0m\n'
  exit 0
fi

# ---------- 部署 ----------
step "开始部署"
cd "$HERE" || exit 1
if [ -n "$BASE_TOKEN" ]; then
  python3 deploy.py --base-token "$BASE_TOKEN"
else
  python3 deploy.py --new-base --base-name "$BASE_NAME"
fi
RC=$?

if [ "$RC" -eq 0 ]; then
  cat <<'TIP'

────────────────────────────────────────
装完之后还有两步（脚本替不了）：

1. 填人：把三位审核人的飞书账号填进
   「一审人 / 二审人 / 三审人」三列。

2. 开权限：表格右上角「分享」→ 组织内可编辑。
   不开这一步，审核人点卡片上的「通过」不会生效。

3. 验证：新增一行测试稿件 → 一审人应收到卡片 →
   点「通过」→ 刷新表格看「当前环节」是否变成「待二审」。
────────────────────────────────────────
TIP
else
  printf '\n\033[31m部署中断（退出码 %s）。\033[0m 按顺序排查：\n' "$RC"
  if [ -n "$BASE_TOKEN" ]; then
    printf '  1. token 对不对：就是链接里 base/ 后面那串，别带上 ?from= 之后的部分\n'
    printf '  2. 这个 Base 你打得开吗：打不开说明没权限，先让管理员加你\n'
    printf '  3. 登录的是同一个企业吗：%s auth login 换账号\n' "${LARK:-lark-cli}"
  else
    printf '  1. 云空间还有配额吗（企业盘满了建不了）\n'
    printf '  2. 登录账号有没有建 Base 的权限\n'
    printf '  3. 换个名字重试：./setup.sh --name "台账2"\n'
  fi
  printf '  还是不行就删掉半成品再跑一次，重复跑是安全的（已存在的表会跳过）。\n'
fi
exit "$RC"
