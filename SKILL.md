---
name: negative-sentiment-monitor
description: "负面舆情监控与投诉方案生成 Skill：45 个已注册采集位（4 条在线通道）、252 个负面词、25 条规则，来源可信度/传播/交叉核实参考信号，SQLite 本地留档，CLI/MCP/对话入口，邮件与 Webhook 告警；投诉只生成待人工审核的草稿，不自动提交。"
display_name: "负面舆情监控与投诉草稿"
display_name_en: "Negative Sentiment Monitor & Complaint Drafts"
description_zh: "本地优先的负面舆情监控与投诉方案生成工具：45 个已注册采集位（4 条在线通道），252 个负面词与 25 条规则，来源可信度/传播/交叉核实参考信号，SQLite 留档，20 个 MCP 工具，告警与实验性日报导出。投诉仅生成供人工审核的草稿，不自动提交，不保证投诉结果。"
description_en: "A local-first skill for negative sentiment monitoring and complaint drafting: 45 registered source slots (4 live channels), 252 negative terms, 25 rules, heuristic source and cross-check signals, SQLite storage, 20 MCP tools, alerts and experimental report exports. Complaint output is a draft for human review only; nothing is auto-submitted and no outcome is guaranteed."
version: 3.0.0
author: "Skill of Me"
tags:
  - 舆情监控
  - 投诉处理
  - 溯源核实
license: MIT
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, WebFetch, WebSearch
---

# 负面舆情监控与一键投诉处理 Skill

**版本**: v3.0.0 | **类型**: WorkBuddy 专家包 | **分类**: 办公自动化

## 功能概述

本地优先的负面舆情监控与投诉方案生成 Skill。v3.0.0 在仓库中注册了 45 个采集位（24 权威媒体、11 论坛社区、5 社交、3 AI 问答、2 财经资讯），其中只有 4 条在线通道已实装，其余为 degraded 模板，不应计入可用数据源。提供源头识别、传播追踪与交叉核实等参考信号、定时配置和不自动提交的投诉草稿。

## 核心功能

### 1. 采集位登记（45 个，5 大分类；4 条在线通道）

| 分类 | 数量 | 代表平台 / 注册 ID | 状态 |
|------|-----:|--------------------|------|
| 权威媒体 | 24 | xinhua、people、cctv、yicai、caixin、thepaper 等 | 24 个 degraded 模板 |
| 论坛社区 | 11 | zhihu、tieba、eastmoney、xueqiu、tiantian、tonghuashun、gelonghui、xueqiu_mobile 等 | 东方财富 live；其余 10 个 degraded 模板 |
| 社交平台 | 5 | wechat、weibo、xiaohongshu、toutiao、baijiahao | 微信 live（搜狗微信）；其余 4 个 degraded 模板 |
| AI 问答 | 3 | doubao、deepseek、kimi | 3 个 degraded 模板 |
| 财经资讯 | 2 | baidu_news、sina_finance | 2 条 live |
| **合计** | **45** | 完整列表见 scripts/search_engine.py:51-70 | **4 条 live + 41 个 degraded 模板** |

**4 个在线实装通道**（`crawler_live_channels.py`）：
- SogouWechatChannel — 微信文章（搜狗微信搜索）
- BaiduNewsChannel — 百度资讯（会话指纹 + 配速 + 熔断落盘）
- EastmoneyLiveChannel — 东方财富（站内 API JSONP）
- SinaFinanceChannel — 新浪财经（站内搜索 GBK）

其余 41 个注册位是 degraded 模板，不是在线数据源；以 status 返回的 platform_capabilities 为准。

### 2. 源头溯源与传播路径追踪（source_tracer.py，启发式参考信号）

**SourceIdentifier 源头媒体识别**：
- 自动从内容提取来源引用（"据XX报道"、"来源：XX"、"转自XX"、"XX网/报/台 记者"）
- 来源可信度评分：央媒=0.9 / 省级媒体=0.7 / 商业媒体=0.5 / 自媒体=0.4 / 匿名=0.2
- 来源分类：首发确认 / 疑似转载 / 来源不明

**OriginTracer 传播路径追踪**：
- 基于发布时间和内容指纹判断首发 vs 转载
- 构建传播链：首发平台 → 最早转载 → 最新传播
- 跨平台传播统计：传播平台数、转载次数、时间跨度
- 传播风险等级评估：高/中/低

**ContentVerifier 交叉核实验证**：
- 多源交叉比对：同一事件多个独立来源的报道一致性
- Agreement Score（一致度评分）：多源确认率
- 矛盾检测：发现不同来源之间的事实冲突
- 真实性概率计算：基于来源数量、来源权威性、报道一致性

以上均为启发式参考信号，不是事实认定；ContentVerifier 只在同平台本轮有 ≥2 条新结果时对这一批交叉核实，不跨全网。

### 3. 扫描管线自动编排（scan_pipeline.py）

一次 `run_scan` 完整链路：
1. 并行搜索（ThreadPoolExecutor，6 workers）→ 结果缓存（TTL 24h）
2. URL 指纹去重（跨扫描增量）
3. 情感分析（词典 + 规则引擎 + 误报过滤）
4. **源头溯源**（自动识别来源媒体、计算可信度、追踪传播路径）
5. **内容核实**（同平台本轮 ≥2 条 fresh 结果的交叉验证 + 事实核查参考信号）
6. 负面入库（SQLite）
7. 转载注册（SpreadTracker）
8. **告警尝试**（配置后通过 webhook / SMTP，仅紧急/严重；alerts_sent 不等于送达）
9. **人工投诉草稿**：投诉方案由 complain 命令或 MCP 工具单独触发生成，不在扫描管线中自动生成、自动提交或保证结果。

### 4. 智能负面识别（sentiment_analyzer.py）

三大引擎协同：
- **SentimentAnalyzer**：252 负面词 / 45 正面词 / 误报过滤 / 三级严重度
- **KeywordMatcher**：simple / regex / boolean（AND/OR/NOT 递归下降解析器）
- **RuleEngine**：25 条规则（keyword/regex/boolean/context）

### 5. 投诉方案草稿（不自动提交）

- **FactChecker**：数值矛盾 + 名称错误 + 时间错误 + 状态错误 + 逻辑矛盾 + **来源可靠性评估**
- **ComplaintStrategyEngine**：事实核查 → 8 类分类 → 渠道选择 → 文案生成 → 启发式成功率估计（不是真实统计）
- **平台适配器**（`platform_adapters.json`）：17 个平台配置（含投资论坛专用投诉模板）
- **ComplaintSubmitter 仅占位**：不在 CLI / 扫描管线中调用；是否安装 Playwright 都不代表可以自动提交。其 success、SIM 编号或本地编号不能当作真实回执；请把输出当作待审核草稿，自行通过官方渠道提交并保留凭证。

### 6. 告警与通知

- Webhook 通知（钉钉 markdown 格式）
- SMTP 邮件告警（SSL/非SSL）
- 仅对 urgent / serious 且开启告警时尝试通知；未配置渠道不保证送达，alerts_sent 也不是送达回执

### 7. 报告与知识库

- **日报导出（实验性）**：report 可写出 Excel、Word 与图表，但当前存在字段错位：Excel 平台可能显示“未知”、明细为空；Word 可能写成 0 条且缺 .docx 扩展名，情感饼图会失败。现有测试只检查文件存在；请以 negatives / SQLite 为准，详见 README「已知问题与边界」。
- **知识库同步**：Ima / Dify / Obsidian / 本地 Markdown 四适配器

### 8. 三种使用入口

**CLI**（8 组命令）：
```bash
python scripts/cli.py init
python scripts/cli.py monitor add --name 阿里巴巴 --type company --keywords 阿里巴巴,淘宝
python scripts/cli.py scan --keywords 阿里巴巴 --platforms eastmoney,xueqiu,tonghuashun
python scripts/cli.py scan --monitor 阿里巴巴 --platforms eastmoney,baidu_news --max 10
python scripts/cli.py negatives --severity urgent --today
python scripts/cli.py report --days 1
python scripts/cli.py complain <ID>
python scripts/cli.py schedule set --name 每日扫描 --freq daily --time 09:00 --install
python scripts/cli.py status
```

说明：scan 没有 --trace-source / --verify 参数；溯源和核实由管线默认开关控制。

**MCP 工具服务器**（20 个工具）：
```bash
python scripts/mcp_server.py
```
工具覆盖：监控管理、扫描分析（含溯源/核实）、投诉、报告、调度、知识库、系统状态

**对话式交互**：
```
添加公司监控:阿里巴巴,别名:阿里,天猫,淘宝
扫描全部平台
为第 3 条负面舆情生成投诉草稿
每天上午 9 点扫描
查询今天的扫描结果
```

### 9. 任务调度与日历

- 调度配置（daily/weekly/biweekly/monthly）可保存；但 Windows 计划任务注册未完成。
- `--install` 当前不可用：`scheduler.py:182` 指向不存在的 `scripts/run_scan.py`；`weekly --day` 在 next_run（0=周一）与 schtasks 映射（0=SUN）间冲突，`monthly --day` 被忽略。需先修复并实机验证，不能当作已有自动扫描能力。
- iCalendar 导出

## 配置说明

### 监控配置 (data/monitors.json)

```json
[{"id":"xxx","name":"阿里巴巴","type":"company","keywords":["阿里巴巴","阿里"],"aliases":["天猫","淘宝"],"enabled":true}]
```

### 调度配置 (data/schedule_config.json)

```json
{"tasks":[{"id":"xxx","name":"每日扫描","frequency":"daily","time":"09:00","platforms":["all"],"enabled":true}],"notification":{"enabled":true,"webhook_url":"https://..."}}
```

## 数据存储

| 文件 | 说明 |
|------|------|
| `data/monitor.db` | SQLite 主库，6 张表：monitors、scan_results、negative_items、complaints、complaint_progress、calendar_events |
| `data/search_cache.json` | 搜索缓存（TTL 24h） |
| `data/circuit_breaker.json` | 熔断状态 |
| `data/schedule_config.json` | 调度配置 |
| `data/archives/` | 存档目录 |
| `data/exports/` | 报告导出目录 |

## 依赖说明

requirements.txt 中的运行时依赖均可选，缺少时对应功能降级或返回空：

| 依赖 | 用途 | 降级行为 |
|------|------|----------|
| requests>=2.28 | 4 条 live 通道、Webhook | 缺失时在线通道返回空（不实装在线抓取） |
| openpyxl>=3.0 | Excel 导出 | 降级为 CSV |
| python-docx>=0.8.11 | Word 导出 | 降级为 TXT |
| matplotlib>=3.5 | 可视化图表 | 跳过图表 |
| playwright>=1.40 | 仅 complaint_submitter 占位代码 | 不参与 CLI 草稿流程，不是真实提交 |
| pytest>=7.0 | 测试 | 仅开发 |

## 测试

```bash
python runtests.py                    # 全部测试
python runtests.py tests/test_scan_pipeline.py -q  # 特定测试
```

## 合规说明

- 代码没有实现 robots.txt 自动检查；请自行确认目标站点条款、robots 与适用法律，自行控制请求频率，必要时停用。
- 4 条在线通道只请求公开页面或公开接口，带请求配速、UA 池与熔断；缺失 requests、解析失败或熔断时返回空结果。其余 41 个是未实装在线抓取的 degraded 模板。
- 本地存储为主，云端同步需授权；避免把含 Webhook、邮箱或业务数据的运行时配置提交到仓库。
- 投诉内容需真实合法，先人工审核，再通过官方渠道提交；本项目没有自动提交。
- 来源可信度、传播、交叉核实与事实核查均为启发式参考信号，不是事实或法律结论。

## 版本历史

- **v3.0.0** (2026-09-14): 全面扩展与溯源核实
  - 平台注册位扩至 45（4 条在线通道，其余为 degraded 模板）：新增权威媒体（第一财经/21世纪经济报道/每日经济新闻/经济观察报/和讯网/央视财经/新华财经/南方日报/凤凰网/搜狐/网易等）、投资论坛（天天基金/同花顺/格隆汇/好买基金/公募基金论坛/格雷资产）
  - 新增源头溯源模块（source_tracer.py）：SourceIdentifier 来源识别+可信度评分、OriginTracer 传播路径追踪、ContentVerifier 多源交叉核实验证
  - 扫描管线集成溯源核实：搜索→分析→溯源→核实→入库→告警；投诉方案由独立命令生成，不自动提交
  - 平台适配器扩展至 17 个（含投资论坛专用投诉模板：东方财富股吧/雪球/天天基金/同花顺/格隆汇）
  - 转载追踪域名映射扩展至 40+ 平台
- **v2.0.0** (2026-09-11): 架构升级
  - 扫描编排管线、CLI/MCP 双入口、4 个在线实装通道、邮件告警、知识库 4 适配器、一键日报
- **v1.4.0** (2026-09-11): 全面优化
  - 情感词典扩充、规则库扩展、误报过滤、代码质量修复
- **v1.3.0** (2026-09-11): 转载与舆情演绎监控
- **v1.2.0** (2026-09-11): 存档管理系统
- **v1.1.0** (2026-09-11): 投诉系统增强
- **v1.0.0** (2026-09-11): 首次发布