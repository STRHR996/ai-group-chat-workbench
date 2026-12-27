# 供应商与成员参考（providers.md）

## 1. 10 位默认成员与接口

| id | 名字 | 供应商类型 | Base URL（默认） | 环境变量 Key | 角色 |
|----|------|-----------|------------------|--------------|------|
| gpt | ChatGPT | openai | https://api.openai.com/v1 | `OPENAI_API_KEY`（模型 `OPENAI_MODEL`） | 总工程师 |
| claude | Claude | anthropic | https://api.anthropic.com | `ANTHROPIC_API_KEY`（`ANTHROPIC_MODEL`） | 数学与审稿 |
| gemini | Gemini | openai | https://generativelanguage.googleapis.com/v1beta/openai | `GEMINI_API_KEY`（`GEMINI_MODEL`） | 情报检索 |
| grok | Grok | openai | https://api.x.ai/v1 | `XAI_API_KEY`（`XAI_MODEL`） | 红队质疑 |
| deepseek | DeepSeek | openai | https://api.deepseek.com/v1 | `DEEPSEEK_API_KEY`（`DEEPSEEK_MODEL`） | 推理与算法 |
| qwen | 千问 Qwen | openai | https://dashscope.aliyuncs.com/compatible-mode/v1 | `DASHSCOPE_API_KEY`（`DASHSCOPE_MODEL`） | 中文与开源 |
| kimi | Kimi | openai | https://api.moonshot.cn/v1 | `MOONSHOT_API_KEY`（`MOONSHOT_MODEL`） | 长文整理 |
| glm | 智谱 GLM | openai | https://open.bigmodel.cn/api/paas/v4 | `ZHIPU_API_KEY`（`ZHIPU_MODEL`） | 写作与办公 |
| doubao | 豆包 | openai | https://ark.cn-beijing.volces.com/api/v3 | `ARK_API_KEY`（`ARK_MODEL`） | 日常助手 |
| ollama | Ollama 本地 | ollama | http://127.0.0.1:11434/v1 | 不需要（模型 `OLLAMA_MODEL`） | 本地观察员 |

- 通用兜底：`AIGC_MODEL_<ID大写>`（如 `AIGC_MODEL_GPT`）优先于上表的 `<前缀>_MODEL`。
- 模型名请以各供应商控制台为准（示例：`gpt-4o-mini`、`claude-sonnet-4-20250514`、`deepseek-chat`、`qwen-plus`、`moonshot-v1-8k`、`glm-4-flash`、`doubao-1-5-lite-32k-250115`；豆包/火山方舟通常要填接入点 id `ep-...`）。
- `provider=anthropic` 走 `/v1/messages`（`x-api-key` + `anthropic-version: 2023-06-01`，max_tokens 默认 1200）；其余走 OpenAI 兼容的 `/chat/completions`（Bearer）。
- `provider=codex` 调用本机 Codex CLI（`codex exec --skip-git-repo-check <prompt>`），路径可用环境变量 `CODEX_CMD` 指定。
- 任意 OpenAI 兼容的新供应商：把 `provider` 设为 `openai`、改 `base_url`、`model`、`api_key` 即可。

## 2. 环境变量速查

```bat
set OPENAI_API_KEY=sk-...
set ANTHROPIC_API_KEY=sk-ant-...
set DEEPSEEK_API_KEY=sk-...
set ZHIPU_API_KEY=xxxx.yyyy
set DASHSCOPE_API_KEY=sk-...
set MOONSHOT_API_KEY=sk-...
set GEMINI_API_KEY=...
set XAI_API_KEY=xai-...
set ARK_API_KEY=...
set OLLAMA_MODEL=qwen3:8b
rem 可选
set AIGC_HOME=D:\AIGroupChatData
set CHERRY_DB=D:\CherryStudioData\Data\cherrystudio.sqlite
```

## 3. 自定义成员

在 `scripts/workbench.py` 的 `DEFAULT_MEMBERS` 追加一项：

```python
{"id": "myai", "name": "我的模型", "vendor": "自建", "color": "#ff7ab6", "role": "专项助手",
 "persona": "你是……，回答……。署名 我的模型。",
 "provider": "openai", "base_url": "https://api.example.com/v1", "model": "your-model", "api_key": "",
 "caps": ["关键词1", "关键词2"]}   # caps 用于离线规则分工的关键词命中
```

`id` 需唯一；`color` 用作头像圆与名字颜色（浅色头像会自动配深色字）。`role` 会显示在左侧栏，`persona` 作为 system prompt 发给该成员。

## 4. 群聊分工逻辑

1. 若消息里有 `@名字 / @id / @vendor` → 点名，直接分给被点名成员。
2. 否则若开启自动分工且存在在线成员 → 选一位在线成员当"调度官"，要求只输出
   `{"assignments":[{"id":"成员id","task":"具体任务"}]}`（1–3 条）；解析成功即按此分工。
3. 调度官调用失败或无在线成员 → `_rule_plan`：按 `caps` 关键词计分取前 3 名；全不命中时长消息分给 claude + gpt，短消息给 doubao。
4. 每位被分到的成员：先在其私聊框写入「【大群任务】」系统提示 → 带着大群最近 14 条上下文调用其模型 → 回复以成员气泡发到大群，并在私聊框留下「【在大群回复】」副本。未接入模型的成员只产生一条"⚠️ 未接入模型"提示。