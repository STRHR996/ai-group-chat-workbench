# AI 群聊工作台 · ai-group-chat-workbench

把 **10 个 AI 模型当成 10 位成员（人）**：每人一个私聊框 + 一个大群「AI 研究员天团」。你在群里发一句话，它们自己分辨谁负责哪一部分，各自回到群里交作业。

本仓库同时是一个可安装的 **Agent Skill**（根目录 `SKILL.md`）。

## ✨ 特性

- **大群 + 私聊框**：左侧成员栏（圆形头像 + 厂牌·角色 + 在线状态点），点谁就进谁的私聊框
- **自主分工**：在线“调度官”模型输出 JSON 分工；没有在线模型时自动降级为关键词规则分工；支持 `@名字` 点名
- **10 位默认成员**：ChatGPT、Claude、Gemini、Grok、DeepSeek、千问 Qwen、Kimi、智谱 GLM、豆包、Ollama 本地
- **多提供商接入**：OpenAI 兼容接口（`/chat/completions`）、Anthropic Messages、本地 Ollama、本机 Codex CLI；界面内「测试连接」真实探测
- **高级暗色 UI + 开机动画**：Canvas 自绘圆角气泡 / 分工卡片 / 系统胶囊；启动时旋转光点 + 进度条逐个唤醒成员，点击可跳过
- **零第三方依赖**：单文件 Python + tkinter（Python 3.7+ 即可，Win / macOS / Linux）
- **数据只在本机**：`data/settings.json` 存配置、`data/chats.json` 存聊天记录；也可用环境变量提供 Key（不落盘）

## 🚀 快速开始

```bat
:: Windows（无黑窗）
start "" pythonw scripts\workbench.py
:: Windows（调试）
python scripts\workbench.py
```

```bash
# macOS / Linux
python3 scripts/workbench.py
```

启动后点左下角 **模型设置** → 选一位成员 → 填供应商 / Base URL / 模型名 / API Key → **保存此成员** → **测试连接**。状态点变绿即已接入。

也可以直接用环境变量（详见 [references/providers.md](references/providers.md)）：

```bat
set OPENAI_API_KEY=sk-...
set ANTHROPIC_API_KEY=sk-ant-...
set DEEPSEEK_API_KEY=sk-...
set ZHIPU_API_KEY=xxxx.yyyy
set OLLAMA_MODEL=qwen3:8b
```

## 🗂️ 作为 Skill 安装

把整个仓库放进你的 skills 目录（保持 `SKILL.md` 在根目录，例如 `~/.claude/skills/ai-group-chat-workbench/`），或在支持 `npx skills add` 的环境里直接安装本仓库。Skill 触发词：AI 群聊工作台、多个 AI 群聊、所有 AI 模型放进一个群、AI 自主分工。

```
ai-group-chat-workbench/
├── SKILL.md              # Skill 定义（触发条件 + 使用说明）
├── scripts/workbench.py  # 工作台主程序（单文件）
└── references/providers.md  # 供应商 Base URL / 环境变量 / 扩展成员说明
```

## 🔐 隐私

- API Key 仅保存在本机（`AIGC_HOME` 或默认 `data/settings.json`，已被 `.gitignore` 忽略），不会上传到任何第三方服务器，除了你自己的模型提供商接口。
- 请勿把 `data/`、`logs/` 或任何 `.json` 密钥文件提交到仓库。

## 📄 License

MIT © 2026 STRHR996