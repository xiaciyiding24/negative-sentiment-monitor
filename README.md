# negative-sentiment-monitor
**Start here / 从这里开始** · [⚡ Quickstart / 30 秒上手](#quickstart) · [English](#english) · [Download ZIP / 下载](https://github.com/xiaciyiding24/negative-sentiment-monitor/releases/latest/download/negative-sentiment-monitor.zip) · [All 30 Skills / 全部合集](https://github.com/xiaciyiding24/xiaciyiding24)

<a id="top"></a>

![负面舆情监控与一键投诉处理 — Negative Sentiment Monitor 封面](assets/cover.png)

> **负面舆情监控与一键投诉处理** — 45 个已注册采集位（其中 4 条在线通道）、252 个负面词、25 条规则；来源可信度、传播追踪与交叉核实只作参考信号。SQLite 本地留档，CLI / MCP / 对话三入口，20 个 MCP 工具。**投诉只生成待人工审核的草稿，不会自动提交。**
>
> **Negative Sentiment Monitor** — 45 registered source slots (4 live channels), 252 negative terms, 25 rules, heuristic source/spread/cross-check signals, local SQLite storage, CLI/MCP/chat entry points and 20 MCP tools. **Complaint output is a draft for human review — never auto-submitted.**

[中文详解 ↓](#guide) · [English ↓](#english) · [⚡ 30 秒上手](#quickstart) · [![Download ZIP](https://img.shields.io/badge/Download_ZIP-2ea44f?style=for-the-badge&logo=github&logoColor=white)](https://github.com/xiaciyiding24/negative-sentiment-monitor/releases/latest/download/negative-sentiment-monitor.zip)

<!-- quickstart:start -->
<a id="quickstart"></a>
## ⚡ 30 秒上手 · 30-second quickstart

**让 Agent 自己装（推荐）** — 把仓库链接发给支持 `SKILL.md` 的 Agent（Claude Code / Codex / WorkBuddy 等），或直接粘贴：

> 请安装并启用 `negative-sentiment-monitor` Skill：https://github.com/xiaciyiding24/negative-sentiment-monitor 。先读 SKILL.md，运行 `python scripts/cli.py --help` 确认环境；再 `init`、添加一个监控对象，只用在线通道做一次小范围扫描，并告诉我结果或报错。投诉只生成待人工审核的草稿，不要自动提交。

**Let your Agent install it** — paste this into a skill-capable agent:

> Install the `negative-sentiment-monitor` skill from https://github.com/xiaciyiding24/negative-sentiment-monitor. Read SKILL.md, check `python scripts/cli.py --help`, initialize the store, add one monitor, and run one small scan on live channels. Complaint output is a draft for human review only — do not submit anything. Report the results or any errors.

[![Download ZIP](https://img.shields.io/badge/Download_ZIP-2ea44f?style=for-the-badge&logo=github&logoColor=white)](https://github.com/xiaciyiding24/negative-sentiment-monitor/releases/latest/download/negative-sentiment-monitor.zip) [![All 30 Skills](https://img.shields.io/badge/All_30_Skills-0969da?style=for-the-badge&logo=github&logoColor=white)](https://github.com/xiaciyiding24/xiaciyiding24)

⭐ [喜欢就点个 Star / Star this repo](https://github.com/xiaciyiding24/negative-sentiment-monitor/stargazers) — 你的 Star 会帮助更多人发现这个 Skill。/ Your star helps more people discover it.

**手动克隆与运行 / Clone and run by hand**（Windows PowerShell，或任何有 Git + Python 的 shell）：

```bash
# 一条命令安装（推荐，自动识别 SKILL.md）/ one-command install via skills CLI
npx skills@latest add xiaciyiding24/negative-sentiment-monitor
# 或者 / or clone the repo
git clone https://github.com/xiaciyiding24/negative-sentiment-monitor.git
cd negative-sentiment-monitor
python -m pip install -r requirements.txt
python scripts/cli.py init
python scripts/cli.py monitor add --name "示例品牌" --type company --keywords "示例品牌,示例产品" --aliases "示例"
python scripts/cli.py scan --monitor "示例品牌" --platforms eastmoney,baidu_news --max 10
python scripts/cli.py negatives --today
```

**环境与依赖 / Environment & dependencies**：Windows 11 + Python 3.13.15 实测；建议 Python 3.10+，无需 Node.js。`requirements.txt` 里的包全部可选但建议装齐：`requests` 驱动 4 条在线通道，`openpyxl` / `python-docx` / `matplotlib` / `wordcloud` 是报告导出与图表增强，`playwright` 只用于未接入的提交器占位代码，`pytest` 仅测试。缺 `requests` 时在线通道返回空；缺 `openpyxl` / `python-docx` 时导出降级为 CSV / TXT。
<!-- quickstart:end -->

---

<a id="guide"></a>
## 中文详解

### 它是什么

`negative-sentiment-monitor` 是一个带 `SKILL.md` 的本地优先负面舆情工作包：Python 负责采集、规则识别、SQLite 留档和导出，Agent 可按 `SKILL.md` 调用 CLI 或 MCP 工具。适合品牌、公关和客服做**初筛、留档与投诉材料准备**；它不是法律意见，也不保证抓全、判断准确或投诉成功。

**先看清覆盖口径**：`SearchEngine({}).crawlers` 中有 45 个已注册采集位，但只有 4 条在线通道已实装——微信（搜狗微信）、东方财富、百度资讯、新浪财经；其余 41 个是 `degraded` 占位模板，未实装在线抓取，不能当作“可用媒体覆盖”。运行 `python scripts/cli.py status`，查看 `platform_capabilities` 中 `mode: live` 的条目即可核对。

### 可核验的规模（v3.0.0）

| 项目 | 数量 | 说明 |
|------|-----:|------|
| 已注册采集位 | 45 | 24 权威媒体 + 11 论坛社区 + 5 社交 + 3 AI 问答 + 2 财经资讯 |
| 在线实装 | 4 | 微信（搜狗微信）、东方财富、百度资讯、新浪财经；其余 41 个为 `degraded` 模板 |
| 负面词典 | 252 | `sentiment_dict.json` 的去重负面词；另有 45 个正面词、3 个严重度关键词、28 个误报提示词 |
| 负面判定规则 | 25 | `negative_rules.json`：keyword / regex / boolean / context |
| 投诉分类 / 平台适配器 | 8 / 17 | `complaint_categories_enhanced.json` / `platform_adapters.json` |
| MCP 工具 | 20 | stdio JSON-RPC |
| 知识库适配器 | 4 | Ima / Dify / Obsidian / 本地 Markdown |
| SQLite 表 | 6 | monitors、scan_results、negative_items、complaints、complaint_progress、calendar_events |

### 能做什么

- **监控对象**：按公司、人物、产品或关键词建立配置，保存 keywords 与 aliases。
- **扫描与去重**：并行搜索（默认 6 线程，每平台最多 20 条）、搜索结果 TTL 缓存（默认约 24h）与 URL 指纹去重；`--no-cache` 可绕过缓存。
- **负面识别与分级**：词典 + 规则 + 关键词/正则/布尔匹配，给出 urgent / serious / normal 与情感得分。误报提示词只用于提示，不等于结论。
- **溯源与核实参考信号**：SourceIdentifier 用正则识别“据 XX 报道 / 来源：XX”等线索，并给出 0.9 / 0.7 / 0.5 / 0.4 / 0.2 的规则化可信度；OriginTracer 用发布时间和内容指纹比较首发与转载；ContentVerifier 只在**同平台本轮至少有 2 条新结果**时对本批做交叉核实。这些都不能替代人工事实核查。
- **事实核查辅助**：FactChecker 覆盖数值、名称、时间、状态和逻辑矛盾检测，属于启发式提示，不是权威裁判。
- **投诉方案草稿**：`complain <negative_items.id>` 或 MCP `generate_complaint` 输出分类、渠道建议与文案草稿；共 8 个投诉分类、17 个平台适配器。**没有自动提交**，请人工审核后走官方渠道。
- **本地留档**：6 张 SQLite 表记录监控、扫描结果、负面条目、投诉草稿/人工进度和日历事件；不会替你上传数据。
- **告警与调度**：Webhook / SMTP 通知模块，只针对 urgent / serious（送达不保证，需在渠道确认）；Windows 计划任务入口 `schedule set --install` 未完成，见「已知问题与边界」；4 个知识库同步适配器经 MCP 调用。
- **三种入口**：CLI、MCP，以及让装载 SKILL.md 的 Agent 对话式调用（仓库另有 `dialog_parser.py` 解析器可供集成）。

### 安装与使用

解压 ZIP 后，把包含 `SKILL.md` 的根目录放进 Agent 的 Skills 目录；或使用上方的 `git clone` 流程。以下命令都从仓库根目录运行：

```bash
# 初始化：数据目录、knowledge_base、data/exports 与 SQLite
python scripts/cli.py init

# 监控对象（company / person / product / keyword）
python scripts/cli.py monitor add --name "示例品牌" --type company --keywords "示例品牌,示例产品" --aliases "示例"
python scripts/cli.py monitor list
python scripts/cli.py monitor remove --monitor-id MONITOR_ID
```

从 `monitor list` 的输出取得 `MONITOR_ID`；`scan --monitor` 实际使用该对象的 `keywords` 列表。然后：

```bash
# 只查已实装的在线通道，缩小规模先试跑
python scripts/cli.py scan --monitor "示例品牌" --platforms eastmoney,baidu_news --max 10 --workers 2

# 临时关键词 + 指定平台；不传 --platforms 会跑全部已注册位
python scripts/cli.py scan --keywords "示例品牌,示例产品" --platforms baidu_news --max 10
python scripts/cli.py scan --keywords "示例品牌" --no-cache --no-alert

# 查询（输出 JSON）
python scripts/cli.py negatives --today
python scripts/cli.py negatives --severity urgent --today --limit 20
python scripts/cli.py negatives --monitor "示例品牌"

# 投诉草稿：参数是 negative_items 表的 id，不是列表序号
python scripts/cli.py complain 1

# 日报（实验性，字段错位见下文“已知问题与边界”）
python scripts/cli.py report --days 1
python scripts/cli.py report --days 7 --monitor "示例品牌" --no-charts

# 调度与状态
python scripts/cli.py schedule set --name "每日扫描" --freq daily --time 09:00
python scripts/cli.py schedule list
python scripts/cli.py status
```

**注意**：没有 `--trace-source` 或 `--verify` 这类参数；`python scripts/cli.py scan --help` 只有 `--keywords / --platforms / --monitor / --max / --workers / --no-cache / --no-alert`。溯源和交叉核实由管线的默认开关控制，不能用这两个无效参数开启。旧版 README/SKILL 中的示例已纠正。

### MCP 与 Agent 入口

`python scripts/mcp_server.py` 启动 stdio JSON-RPC 服务器，供 MCP 客户端按仓库路径配置。20 个工具：

- 监控：`add_monitor`、`list_monitors`、`update_monitor`、`remove_monitor`
- 扫描与分析：`run_scan`、`get_negatives`、`analyze_text`、`fact_check`、`spread_track`
- 投诉草稿与本地进度：`generate_complaint`、`quick_eliminate`、`list_complaints`、`update_progress`
- 报告 / 调度 / 知识库：`export_report`、`daily_report`、`set_schedule`、`list_schedules`、`sync_knowledge`
- 系统：`get_platform_capabilities`、`get_status`

对话式使用时，让 Agent 先读 `SKILL.md`，再按用户意图选择 CLI 命令或 MCP 工具。当前代码没有自动提交投诉的能力，不要按旧说明自动提交。

### 输出与本地文件

| 路径 | 内容 |
|------|------|
| `data/monitor.db` | SQLite 主库，6 张表；负面明细与历史的主要事实来源 |
| `data/monitors.json` | CLI 添加的监控对象配置（keywords / aliases 等） |
| `data/schedule_config.json` | 调度任务与通知配置；可能含 Webhook 或邮件信息，不要提交 |
| `data/search_cache.json` | 搜索结果缓存（约 24h TTL） |
| `data/circuit_breaker.json` | 在线通道熔断状态，运行时生成，不入库 |
| `data/reports/YYYYMMDD/` | 日报输出；图表在输出目录的 `charts/` 子目录 |
| `data/exports/`、`data/archives/`、`knowledge_base/` | 运行时导出、存档与知识库输出，已加入 `.gitignore` |

CLI 的查询与扫描结果以 JSON 打印到 stdout。**请以 `negatives` 的 JSON 和 SQLite `negative_items` 为事实来源**，不要把当前日报文件当作准确汇总。

### 已知问题与边界（请先读）

- **采集覆盖有限**：45 个已注册采集位中只有 4 条在线通道；其余是未实装在线抓取的降级模板。在线结果依赖关键词与站点可达性，可能为空；不要宣传或期待“全网 / 实时 / 全覆盖”。
- **溯源与核实只是线索**：来源可信度是规则评分；内容交叉核实只做同平台本轮的 ≥2 条新结果，并不是跨全网核查；“真实性概率”、一致性分数或 FactChecker 命中都不能单独作为事实认定或法律依据。
- **投诉不会自动提交**：`complain` 和 MCP 工具只返回投诉方案与文案草稿。`scripts/complaint_submitter.py` 是未接入 CLI/扫描管线的占位实现：它的 `success: True`、`SIM...` 或本地编号并不代表真实提交；请人工核实内容后通过官方渠道提交，并保留真实回执。
- **日报导出当前不准确（实验性）**：用 2 条种子负面数据（weibo urgent、zhihu normal）实测，Excel 概览把平台显示为“未知”、2 条都计为 neutral，明细列大面积为空；Word 正文写“共监控舆情 0 条”、负面详情为空，risk_level 回退为 low；情感分布饼图失败（`All wedge sizes are zero`），只生成平台柱状图；Word 文件还缺少 `.docx` 扩展名（内容仍是 docx）。原因是日报翻平行键与 `ExcelExporter` 期望的英文键不一致，Word / 图表入参键也对不上。现有测试只检查文件存在，没检查内容。**修复前请用 `negatives` / SQLite 人工核对并导出。**
- **时间窗口口径**：`report --days 1` 的 SQL 条件是 `date(created_at) >= 昨日日期`，包含今天和昨天，不是严格 24 小时；日报默认写入日期目录。
- **初始化小瑕疵**：`init` 可能额外创建空的 `data/data` 目录；不影响查询。
- **调度（未完成，勿依赖自动执行）**：`schedule set` 会写配置；`--install` 调用 `schtasks /Create`，但命令指向仓库中不存在的 `scripts/run_scan.py`（也没有可用的 `--task-id` 执行入口）。此外，`weekly` 的 `--day` 在两处约定冲突：`next_run` 按 Python weekday（0=周一），`schtasks` 的映射却是 0=SUN、1=MON；`monthly` 的 `--day` 被忽略并固定为 `/D 1`。因此不要把定时任务当作可用的自动扫描能力，需先修复并实机验证注册与执行。
- **通知不保证送达**：告警尝试只针对 urgent / serious；返回的 `alerts_sent` 不是邮件/Webhook 送达回执，需在真实通知渠道里确认。
- **合规责任在使用者**：在线通道只请求公开页面或公开接口，有随机 UA 与配速、熔断，但代码**没有实现 robots.txt 自动检查**，也没有每站限速合规保证。请自行核对目标站点条款与 robots、适用法律和隐私要求；不要用本工具骚扰、造谣或批量提交虚假投诉。
- **提示**：项目按仓库现状提供，不构成法律建议；投诉内容必须真实合法，发送前请人工审核并保留证据。

### 测试

```bash
python runtests.py
python -m pytest -q --disable-warnings
python -m pytest tests/test_delivery_guard.py -q
```

本发布快照的基线结果：`python -m pytest -q --disable-warnings` 为 **277 passed, 1 failed**。失败是 `tests/test_delivery_guard.py::TestDeliveryGuard::test_avatar_exists`：断言 `avatars/expert.png` 的父目录存在，但源包没有 `avatars/`（平台按旧约定生成头像）；这是已有的打包守卫问题，与文档或封面无关。你可以用 `python clean.py` 清理测试缓存与运行时文件。

### 合规与安全

- 仅将公开页面/公开接口作为在线通道来源；尊重目标站点规则，必要时停用。
- 本地 SQLite、缓存、配置和报告都可能含业务敏感信息；提交 issue 或分享截图前先脱敏。
- 投诉事实、证据和法律依据由人核对；不要伪造材料、不要用投诉骚扰他人。

### License

MIT License © 2026 xiaciyiding24 · 可自由使用、复制、修改、合并、发布、分发、再许可及销售，须保留版权与许可声明。见 [LICENSE](LICENSE)。

---

<a id="english"></a>
## English

### What it is

`negative-sentiment-monitor` is a Windows-local Python toolkit for negative-sentiment triage and complaint drafting, packaged as an Agent Skill (`SKILL.md`) with a CLI, a stdio MCP server and a local SQLite store. It fits PR, social and customer-support teams that want a repeatable **monitor objects → scan → classify → keep records → prepare a human-reviewed complaint draft** workflow. It is not legal advice and does not promise complete coverage, correct conclusions or successful takedowns.

**Coverage, stated plainly.** `SearchEngine({}).crawlers` registers 45 source slots, but only four are implemented live channels: WeChat (Sogou WeChat search), Eastmoney, Baidu News and Sina Finance. The other 41 are degraded placeholder templates with no live fetch — do not treat them as working sources. Run `python scripts/cli.py status` and check the entries with `mode: live` under `platform_capabilities` to verify.

### Verified scope (v3.0.0)

| Item | Count | Notes |
|------|------:|-------|
| Registered source slots | 45 | 24 media + 11 forums/communities + 5 social + 3 AI Q&A + 2 finance/news |
| Live channels | 4 | WeChat (Sogou WeChat), Eastmoney, Baidu News, Sina Finance; the other 41 are `degraded` templates |
| Negative dictionary | 252 | Unique negative terms in `sentiment_dict.json`; also 45 positive terms, 3 severity keywords and 28 false-positive hints |
| Negative rules | 25 | `negative_rules.json`: keyword / regex / boolean / context |
| Complaint categories / platform adapters | 8 / 17 | `complaint_categories_enhanced.json` / `platform_adapters.json` |
| MCP tools | 20 | stdio JSON-RPC |
| Knowledge-base adapters | 4 | Ima / Dify / Obsidian / local Markdown |
| SQLite tables | 6 | monitors, scan_results, negative_items, complaints, complaint_progress, calendar_events |

### What it can do

- **Monitor objects**: create company, person, product or keyword targets with keywords and aliases. Note that `scan --monitor` resolves the target's `keywords` list; aliases are stored but are not expanded at scan time — include a term in `--keywords` if you want it searched.
- **Scan and deduplicate**: parallel search (default 6 workers, up to 20 results per platform), a search cache with roughly 24h TTL and URL-fingerprint deduplication. `--no-cache` bypasses the cache.
- **Flag and grade**: a dictionary, a rule engine and keyword/regex/boolean matching yield urgent / serious / normal plus a sentiment score. False-positive hints are prompts for review, not conclusions.
- **Heuristic tracing and verification signals**: SourceIdentifier uses regex cues such as “据 XX 报道” / “来源：XX” and assigns rule-based credibility scores of 0.9 / 0.7 / 0.5 / 0.4 / 0.2; OriginTracer compares publish time and content fingerprints for first-post vs reprint hints; ContentVerifier only cross-checks a same-platform fresh batch when at least 2 new results exist in that batch. None of this is a substitute for human fact-checking.
- **Fact-check assistance**: FactChecker covers numeric, name, time, status and logical contradictions as heuristic flags, not final truth.
- **Complaint drafting**: `complain <negative_items.id>` or the MCP tool `generate_complaint` returns a category, channel suggestion and draft text, with 8 complaint categories and 17 platform adapters. **Nothing is auto-submitted**; review it yourself and use the official channel.
- **Local records**: six SQLite tables cover monitors, scan results, negative items, complaint drafts/manual progress and calendar events. Nothing is uploaded by these paths.
- **Alerts and scheduling**: Webhook / SMTP notification modules target urgent / serious items only (delivery is not guaranteed; verify in the channel). The Windows task entry point `schedule set --install` is incomplete — see Known issues. Four knowledge-base adapters are available through MCP.
- **Entry points**: CLI, MCP, and conversation through an Agent that has read `SKILL.md` (the repo also ships a `dialog_parser.py` parser for integrations).

### Install and run

Unzip the download and put the root folder (the one containing `SKILL.md`) in your Agent's skills directory, or use the `git clone` flow shown above. Run these commands from the repository root:

```bash
# Initialise data directories, knowledge_base, data/exports and SQLite
python scripts/cli.py init

# Monitor objects (company / person / product / keyword)
python scripts/cli.py monitor add --name "Example Brand" --type company --keywords "Example Brand,Example Product" --aliases "Example"
python scripts/cli.py monitor list
python scripts/cli.py monitor remove --monitor-id MONITOR_ID
```

Take `MONITOR_ID` from the `monitor list` output. Then:

```bash
# Try the four live channels at small scale first
python scripts/cli.py scan --monitor "Example Brand" --platforms eastmoney,baidu_news --max 10 --workers 2

# Temporary keywords + chosen platforms; omitting --platforms means all registered slots
python scripts/cli.py scan --keywords "Example Brand,Example Product" --platforms baidu_news --max 10
python scripts/cli.py scan --keywords "Example Brand" --no-cache --no-alert

# Queries print JSON
python scripts/cli.py negatives --today
python scripts/cli.py negatives --severity urgent --today --limit 20
python scripts/cli.py negatives --monitor "Example Brand"

# Complaint draft: the argument is a negative_items.id, not a list position
python scripts/cli.py complain 1

# Daily report (experimental — see the known defects below)
python scripts/cli.py report --days 1
python scripts/cli.py report --days 7 --monitor "Example Brand" --no-charts

# Scheduling and status
python scripts/cli.py schedule set --name "Daily scan" --freq daily --time 09:00
python scripts/cli.py schedule list
python scripts/cli.py status
```

**Do not pass `--trace-source` or `--verify`**: those flags do not exist and argparse returns "unrecognized arguments". `python scripts/cli.py scan --help` lists only `--keywords / --platforms / --monitor / --max / --workers / --no-cache / --no-alert`. Tracing and cross-checking are controlled by the pipeline defaults, not these flags. Old examples in the previous README/SKILL have been corrected.

**Environment and dependencies**: tested on Windows 11 with Python 3.13.15; Python 3.10+ is recommended and Node.js is not required. Packages in `requirements.txt` are optional but worth installing: `requests` drives the four live channels; `openpyxl`, `python-docx`, `matplotlib` and `wordcloud` enhance exports and charts; `playwright` is only used by the unconnected submitter scaffold; `pytest` is for tests. Without `requests` the live channels return nothing; without `openpyxl` or `python-docx`, exports fall back to CSV or TXT.

### MCP and Agent interface

`python scripts/mcp_server.py` starts a stdio JSON-RPC server that an MCP client can point at the repository path. Its 20 tools are:

- Monitors: `add_monitor`, `list_monitors`, `update_monitor`, `remove_monitor`
- Scan and analysis: `run_scan`, `get_negatives`, `analyze_text`, `fact_check`, `spread_track`
- Complaint drafts and local progress: `generate_complaint`, `quick_eliminate`, `list_complaints`, `update_progress`
- Reports / scheduling / knowledge: `export_report`, `daily_report`, `set_schedule`, `list_schedules`, `sync_knowledge`
- System: `get_platform_capabilities`, `get_status`

In chat, have the Agent read `SKILL.md` first, then choose CLI commands or MCP tools from the user's intent. Current code has no capability to submit a complaint automatically; do not follow old instructions that imply it does.

### Outputs and local files

| Path | Contents |
|------|----------|
| `data/monitor.db` | Main SQLite database, 6 tables; negative details and history are the source of truth |
| `data/monitors.json` | Monitor objects added through the CLI (keywords / aliases etc.) |
| `data/schedule_config.json` | Schedule tasks and notification settings; may contain Webhook or email data — never commit it |
| `data/search_cache.json` | Search cache (about 24h TTL) |
| `data/circuit_breaker.json` | Online-channel circuit state, generated at runtime and not committed |
| `data/reports/YYYYMMDD/` | Daily-report output; charts live in the output directory's `charts/` subfolder |
| `data/exports/`, `data/archives/`, `knowledge_base/` | Runtime export, archive and knowledge-base output, already listed in `.gitignore` |

CLI queries and scan summaries print JSON to stdout. **Treat the `negatives` JSON and SQLite `negative_items` as the source of truth**, not the current daily-report files.

### Known issues and limits (read first)

- **Limited source coverage**: only 4 of the 45 registered source slots are live channels; the rest are degraded templates without live fetching. Results depend on keywords and site availability and may be empty. Do not claim or expect “all of the web”, “real-time” or “full coverage”.
- **Tracing and verification are leads only**: source credibility is rule-scored, and cross-verification only looks at a same-platform fresh batch of 2+ results, not the whole web. A “truth probability”, agreement score or FactChecker hit is not a finding of fact or a legal basis on its own.
- **No complaint submission**: `complain` and its MCP tools only return a plan and draft text. `scripts/complaint_submitter.py` is a placeholder that is not wired into the CLI or scan pipeline; its `success: True`, `SIM...` or locally generated number is not proof of submission. Verify facts manually, file through official channels and keep the real receipt.
- **Daily-report exports are currently inaccurate (experimental)**: with two seeded negative rows (weibo urgent, zhihu normal), the Excel overview showed the platform as “unknown”, counted both rows as neutral and left most detail columns empty. The Word body said “0 items monitored”, had an empty negative-detail section and fell back to risk_level `low`. The sentiment pie chart failed (`All wedge sizes are zero`), leaving only the platform bar chart. The Word file also lacks a `.docx` extension (its content is still docx). The layered cause is that the daily flattener uses Chinese keys while the Excel exporter expects English ones, and the Word/chart payloads use mismatched keys. Existing tests only check that files exist, not their content. Until fixed, use `negatives` / SQLite to verify and export manually.
- **Window boundary**: `report --days 1` uses SQL `date(created_at) >= yesterday's date`, so it includes today and yesterday rather than a strict 24 hours. Reports default to a dated folder.
- **Initialisation quirk**: `init` may also create an empty `data/data` directory; it does not affect queries.
- **Scheduling is incomplete — do not rely on unattended runs**: `schedule set` writes configuration, but `--install` calls `schtasks /Create` pointing to `scripts/run_scan.py`, which does not exist in the repository (there is also no working `--task-id` runner). The weekly `--day` conventions conflict: `next_run` uses Python weekday numbers (0=Monday), while the schtasks mapping is 0=SUN, 1=MON. The monthly `--day` is ignored and hard-coded to `/D 1`. Treat scheduled tasks as unavailable until the code is fixed and tested on a real machine.
- **No delivery guarantee**: alert attempts target urgent / serious only, and the returned `alerts_sent` flag is not an email/webhook delivery receipt. Confirm in the real notification channel.
- **Compliance is the user's responsibility**: the live channels request public pages or public APIs with rotating user agents, pacing and a circuit breaker, but the code performs **no robots.txt checks** and has no per-site compliance guarantee. Check each site's terms and robots, applicable law and privacy duties; do not harass, defame or file false complaints in bulk.
- **Reminder**: provided as-is, without legal advice; complaint content must be truthful and lawful, and should be reviewed by a human with evidence retained before filing.

### Tests

```bash
python runtests.py
python -m pytest -q --disable-warnings
python -m pytest tests/test_delivery_guard.py -q
```

Baseline for this release snapshot: `python -m pytest -q --disable-warnings` gives **277 passed, 1 failed**. The failure is `tests/test_delivery_guard.py::TestDeliveryGuard::test_avatar_exists`: it asserts that the parent of `avatars/expert.png` exists, but the source package has no `avatars/` directory (the platform is expected to generate the avatar under an older convention). This is a pre-existing packaging-guard issue unrelated to these docs or the cover. You can run `python clean.py` to clear test caches and runtime files.

### Compliance and safety

- Only use public pages / public APIs as online sources; respect site rules and stop using a source when needed.
- Local SQLite files, caches, settings and reports may contain sensitive business data; redact before posting an issue or screenshot.
- Humans must verify facts, evidence and legal grounds for a complaint. Do not fabricate material or use complaints to harass others.

### License

[MIT](LICENSE) © 2026 xiaciyiding24

<p align="right"><sub><a href="#top">↑ 中文 / Back to top</a></sub></p>

## 使用边界 / Usage boundaries

- **中文**：请先阅读 `SKILL.md` 与仓库内的 `references/`；核验输入、来源、假设与输出，再用于实际决策。涉及外部发送、提交、付款、投资或隐私数据时，最终操作由用户确认。
- **English**: Read `SKILL.md` and the repository references first. Verify inputs, sources, assumptions and outputs before acting. For external messages, submissions, payments, investments or private data, the user should make the final decision.

