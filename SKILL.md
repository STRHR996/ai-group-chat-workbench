---
name: ai-group-chat-workbench
description: 多 AI 群聊工作台（AI Group Chat Workbench）——把 ChatGPT、Claude、Gemini、Grok、DeepSeek、千问 Qwen、Kimi、智谱 GLM、豆包、Ollama 本地模型定义成 10 位"AI 成员（人）"，每位成员拥有自己的私聊框，并共享一个大群"AI 研究员天团"；用户在大群发指令后，工作台自动分辨谁负责哪一部分、分派到各自私聊框并把答复发回大群。当用户要求：搭建/启动"多个 AI 群聊"、"所有 AI 模型放进一个群"、"AI 自主分工"、"AI 群聊工作台"、给 AI 成员配置多个大模型 API Key、或把本 Skill 装在桌面端运行时使用。
---

# AI 群聊工作台（ai-group-chat-workbench）

一个零第三方依赖的 Python/tkinter 本地桌面应用：深色高级 UI + 开机动画 + 10 位 AI 成员。

```
ai-group-chat-workbench/
├── SKILL.md
├── scripts/
│   └── workbench.py          # 整个工作台（单文件，仅标准库）
└── references/
    └── providers.md          # 各模型供应商的 Base URL、环境变量 Key 映射、成员扩展说明
```

## 快速开始

1. 启动（需 Python 3.7+，自带 tkinter，无需 pip 任何包）：

   Windows（无黑窗，推荐）：
   ```bat
   start "" pythonw scripts\workbench.py
   ```
   Windows（看日志调试）：
   ```bat
   python scripts\workbench.py
   ```
   macOS / Linux：
   ```bash
   python3 scripts/workbench.py
   ```

2. 启动顺序：开机动画（约 2.3 秒，点击可跳过）→ 主界面。左侧为「大群 · AI 研究员天团」和 10 位成员；点任意成员打开与他的私聊框。

3. 给 AI 成员接模型（任选一种）：
   - **界面里配**：点左下角「模型设置」→ 选成员 → 填供应商、Base URL、模型名、API Key → 「保存此成员」/「测试连接」；
   - **环境变量配**：启动前设置 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY`、`DEEPSEEK_API_KEY`、`ZHIPU_API_KEY` 等（映射表见 `references/providers.md`），没在界面里填 Key 的成员会自动使用；
   - **Cherry Studio 导入**：设置弹窗里点「从 Cherry Studio 导入全部 Key」（默认读 `%APPDATA%\CherryStudio\Data\cherrystudio.sqlite`，可用环境变量 `CHERRY_DB` 指定）。
   - 未配置模型的成员状态点为灰色（离线），仍可接收分工提示，但不会生成回复。

4. 在大群里发指令：「发送」后由**在线调度官模型**（优先 glm / gpt / claude / deepseek / qwen / kimi / gemini / doubao / grok / ollama）输出 JSON 分工 → 失败或没有在线模型时自动降级为**离线关键词规则**分工（按成员 `caps` 命中）。`@名字` 可点名指定成员；输入框下方开关可关闭自动分工。

5. 私聊框：直接和某位成员单聊；大群分给他的任务也会出现在他的私聊框里（以「【大群任务】」系统提示呈现）。

## 数据与配置

- 数据目录：`AIGC_HOME` 环境变量，未设置时为 `scripts/../data`（含 `settings.json` 存成员配置、`chats.json` 存聊天记录）；日志在 `logs/app.log`。
- API Key 只保存在本机 `data/settings.json`，不会上传；发布/分享前不要把 `data/` 提交到仓库。
- 成员定义在 `scripts/workbench.py` 的 `DEFAULT_MEMBERS` 列表里：每个成员有 `id / name / vendor / color / role / persona / provider / base_url / model / api_key / caps`。新增模型就复制一项改字段；`provider` 可选 `openai`（任何 OpenAI 兼容接口）/ `anthropic` / `ollama` / `codex`（本机 Codex CLI）/ `none`。

## 验证

- 语法检查：`python -m py_compile scripts/workbench.py`。
- 启动后窗口标题应为「AI 群聊工作台」，程序无标准错误输出；左侧成员栏 10 行 + 大群；发一条群消息应出现蓝色用户气泡、带琥珀竖条的分工卡片与系统提示胶囊。
- 设置弹窗可打开、可保存、可「测试连接」（真实探测一次接口，返回成功/失败原因）。

## 排错

- 返回 `HTTP 429 ... 余额不足或无可用资源包`：该供应商账号无额度，换 Key 或在「模型设置」里切换成员供应商。
- `未登录`/`未找到 Codex CLI`：`codex` 供应商需本机装好并 `codex login`；可用 `CODEX_CMD` 指定路径。
- 本地 Ollama：先启动 Ollama 服务（默认 `http://127.0.0.1:11434/v1`，无需 API Key，填好 model 名如 `qwen3:8b`）。
- Cherry Studio 导入提示失败：旧版 sqlite 无法读取时程序会自动退回正则扫描提取 Key；也可在弹窗里手动填写。
- 详见 `references/providers.md`。