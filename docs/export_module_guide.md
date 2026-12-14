# 舆情监控数据导出模块

## 概述

本模块提供完整的舆情监控数据导出功能，支持 Excel、Word、图表等多种格式，确保中文字体正确显示，图表清晰专业。

## 功能特性

### Excel 导出 (`ExcelExporter`)

- **舆情数据导出** - 支持舆情概览表和舆情明细表
- **投诉记录导出** - 支持投诉记录的完整导出
- **传播分析导出** - 支持传播数据和平台分布导出
- **自动样式设置** - 表头样式、条件格式、列宽自适应
- **CSV 备选** - 当 openpyxl 不可用时自动降级为 CSV

### Word 导出 (`WordExporter`)

- **舆情分析报告** - 生成专业的舆情分析报告
- **存档报告** - 生成舆情处理存档报告
- **中文字体支持** - 自动设置中文字体（宋体/Times New Roman）
- **结构化内容** - 包含概述、平台分布、负面舆情、风险评估等章节
- **TXT 备选** - 当 python-docx 不可用时自动降级为 TXT

### 图表生成 (`ChartGenerator`)

支持以下图表类型：

1. **情感分布饼图** (`sentiment_pie`)
   - 显示正面、负面、中性舆情占比
   - 颜色区分：绿色(正面)、红色(负面)、黄色(中性)

2. **平台分布柱状图** (`platform_bar`)
   - 显示各平台舆情数量对比
   - 支持数值标签显示

3. **时间趋势图** (`timeline_line`)
   - 显示舆情随时间的变化趋势
   - 支持数据点标注和填充区域

4. **风险等级分布图** (`risk_level_bar`)
   - 显示不同风险等级的舆情数量
   - 颜色编码：极高风险(红)、高风险(橙)、中等风险(黄)、低风险(绿)

5. **严重程度热力图** (`severity_heatmap`)
   - 热力图显示舆情严重程度分布
   - 颜色深浅表示数量大小

6. **传播链路图** (`spread_network`)
   - 环形图显示舆情传播平台分布
   - 中心显示总数统计

7. **热词云图** (`wordcloud`)
   - 词云图显示高频关键词
   - 需要安装 wordcloud 库

## 使用示例

### Excel 导出

```python
from export_manager import ExcelExporter

exporter = ExcelExporter("output/exports")

# 导出舆情数据
data = [
    {"platform": "微博", "title": "舆情1", "sentiment": "negative"},
    {"platform": "知乎", "title": "舆情2", "sentiment": "positive"},
]
filepath = exporter.export_sentiment_data(data, "舆情报告.xlsx")

# 导出投诉记录
records = [
    {"complaint_time": "2026-09-11", "platform": "微博", "status": "submitted"}
]
filepath = exporter.export_complaint_records(records)

# 导出传播分析
spread_data = {
    "total_originals": 10,
    "total_reposts": 50,
    "platform_distribution": {"微博": 20, "知乎": 15}
}
filepath = exporter.export_spread_analysis(spread_data)
```

### Word 导出

```python
from export_manager import WordExporter

exporter = WordExporter("output/exports")

# 导出舆情分析报告
report_data = {
    "overview": {"total": 100, "negative": 20, "negative_rate": "20%"},
    "platform_distribution": {"微博": 40, "知乎": 30},
    "negative_items": [{"title": "负面舆情", "platform": "微博"}],
    "risk_level": "medium",
    "suggestions": ["加强监控", "及时处理"]
}
filepath = exporter.export_sentiment_report(report_data, "舆情分析报告.docx")
```

### 图表生成

```python
from export_manager import ChartGenerator

generator = ChartGenerator("output/charts")

# 生成情感分布饼图
sentiment_data = {"positive": 30, "negative": 20, "neutral": 50}
filepath = generator.generate_sentiment_pie(sentiment_data)

# 生成平台分布柱状图
platform_data = {"微博": 40, "知乎": 30, "微信": 20}
filepath = generator.generate_platform_bar(platform_data)

# 生成所有图表
all_charts = generator.generate_all_charts(
    sentiment_data=sentiment_data,
    platform_data=platform_data,
    risk_data={"critical": 5, "high": 10, "medium": 20, "low": 30}
)
```

## 依赖要求

### 必需依赖

- Python 3.7+
- openpyxl (Excel 导出)
- python-docx (Word 导出)
- matplotlib (图表生成)

### 可选依赖

- wordcloud (热词云图生成)

## 安装依赖

```bash
pip install openpyxl python-docx matplotlib
pip install wordcloud  # 可选，用于热词云图
```

## 中文字体支持

模块自动检测并设置中文字体，支持以下字体：

- SimHei (黑体)
- Microsoft YaHei (微软雅黑)
- STHeiti (华文黑体)
- WenQuanYi Micro Hei (文泉驿微米黑)
- Arial Unicode MS

如果系统中没有中文字体，图表中的中文可能显示为方块。

## 测试

运行测试用例：

```bash
cd negative-sentiment-monitor
python -m pytest tests/test_export_manager.py -v
```

## 更新日志

### v2.0 (2026-09-11)

- 新增图表生成器 `ChartGenerator` 类
- 支持 7 种图表类型
- 增强中文字体自动检测
- 添加 `generate_all_charts()` 批量生成方法
- 改进错误处理和日志记录
- 更新测试用例

### v1.0 (2026-09-10)

- 初始版本
- 支持 Excel 和 Word 导出
- 基本图表生成功能
