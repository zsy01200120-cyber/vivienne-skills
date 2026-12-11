# 选题养料沉淀 · Codex 安装与定时说明

本目录是选题养料沉淀流程的 Codex skill 备份，供人工调用或查阅方法；当前定时执行由已有五阶段自动化负责。

## 1. 安装 skill

复制到 Codex skills 目录（目录名 = skill 名）：

```bash
mkdir -p ~/.codex/skills/yangliao-sediment
cp "/path/to/home/Documents/My Knowledge Base/My Knowledge Base/wiki/skills/选题养料沉淀/SKILL.md" ~/.codex/skills/yangliao-sediment/SKILL.md
```

安装后可执行 `codex` 并输入「运行选题养料沉淀」验证 skill 可被识别。

## 2. 当前运行方式

当前已并入 Codex 自动化「Obsidian 每日同步与知识沉淀」，每天 08:30 执行；养料沉淀是第三阶段。不要再创建独立的 09:30 任务，以免重复处理。需调整时间或提示词时，更新现有自动化。

## 3. 相关文件

- Skill 主体：`SKILL.md`
- 养料库：`wiki/projects/Vivienne/短视频对标/选题养料（wiki）/`（只放 9 张主题养料卡）；索引与运行协议位于上一级 `短视频选题/`
- 知识库规则：根目录 `/path/to/home/Documents/KB-system/rules/AGENTS.md`、`/path/to/home/Documents/KB-system/rules/SCHEMA.md`
- 操作审计：根目录 `wiki/log.md`
