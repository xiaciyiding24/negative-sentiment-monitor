"""
数据导出模块 - 支持Excel和Word导出
确保导出内容准确无误，图表清晰专业
"""
import json
import logging
import os
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime
import sqlite3

# 配置日志
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class ExcelExporter:
    """Excel导出器 - 生成专业的Excel报告"""
    
    def __init__(self, output_dir: str = "data/exports"):
        """初始化导出器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_sentiment_data(self, data: List[Dict], filename: str = None) -> str:
        """导出舆情数据到Excel
        
        Args:
            data: 舆情数据列表
            filename: 输出文件名
            
        Returns:
            导出文件路径
        """
        if filename is None:
            filename = f"舆情数据_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        filepath = self.output_dir / filename
        
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
            
            wb = openpyxl.Workbook()
            
            # 舆情概览表
            ws_summary = wb.active
            ws_summary.title = "舆情概览"
            
            # 设置表头样式
            header_font = Font(bold=True, size=12)
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font_white = Font(bold=True, size=12, color="FFFFFF")
            
            # 写入概览数据
            summary_headers = ["平台", "总数", "正面", "负面", "中性", "负面率"]
            for col, header in enumerate(summary_headers, 1):
                cell = ws_summary.cell(row=1, column=col, value=header)
                cell.font = header_font_white
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center")
            
            # 统计各平台数据
            platform_stats = {}
            for item in data:
                platform = item.get("platform", "未知")
                if platform not in platform_stats:
                    platform_stats[platform] = {"total": 0, "positive": 0, "negative": 0, "neutral": 0}
                
                platform_stats[platform]["total"] += 1
                
                sentiment = item.get("sentiment", "neutral")
                if sentiment == "positive":
                    platform_stats[platform]["positive"] += 1
                elif sentiment == "negative":
                    platform_stats[platform]["negative"] += 1
                else:
                    platform_stats[platform]["neutral"] += 1
            
            # 写入统计数据
            row = 2
            for platform, stats in platform_stats.items():
                ws_summary.cell(row=row, column=1, value=platform)
                ws_summary.cell(row=row, column=2, value=stats["total"])
                ws_summary.cell(row=row, column=3, value=stats["positive"])
                ws_summary.cell(row=row, column=4, value=stats["negative"])
                ws_summary.cell(row=row, column=5, value=stats["neutral"])
                
                negative_rate = stats["negative"] / stats["total"] if stats["total"] > 0 else 0
                cell = ws_summary.cell(row=row, column=6, value=f"{negative_rate:.1%}")
                
                # 负面率超过30%标红
                if negative_rate > 0.3:
                    cell.font = Font(color="FF0000", bold=True)
                
                row += 1
            
            # 调整列宽
            for col in range(1, 7):
                ws_summary.column_dimensions[get_column_letter(col)].width = 15
            
            # 舆情明细表
            ws_detail = wb.create_sheet("舆情明细")
            
            detail_headers = ["序号", "平台", "标题", "作者", "发布时间", 
                            "情感倾向", "严重程度", "链接", "摘要"]
            for col, header in enumerate(detail_headers, 1):
                cell = ws_detail.cell(row=1, column=col, value=header)
                cell.font = header_font_white
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center")
            
            # 写入明细数据
            for idx, item in enumerate(data, 1):
                row = idx + 1
                ws_detail.cell(row=row, column=1, value=idx)
                ws_detail.cell(row=row, column=2, value=item.get("platform", ""))
                ws_detail.cell(row=row, column=3, value=item.get("title", ""))
                ws_detail.cell(row=row, column=4, value=item.get("author", ""))
                ws_detail.cell(row=row, column=5, value=item.get("publish_time", ""))
                
                sentiment = item.get("sentiment", "neutral")
                sentiment_cell = ws_detail.cell(row=row, column=6, value=sentiment)
                if sentiment == "negative":
                    sentiment_cell.font = Font(color="FF0000")
                elif sentiment == "positive":
                    sentiment_cell.font = Font(color="00B050")
                
                ws_detail.cell(row=row, column=7, value=item.get("severity", ""))
                ws_detail.cell(row=row, column=8, value=item.get("url", ""))
                ws_detail.cell(row=row, column=9, value=item.get("content", "")[:100])
            
            # 调整列宽
            detail_widths = [8, 12, 40, 15, 20, 12, 12, 50, 60]
            for col, width in enumerate(detail_widths, 1):
                ws_detail.column_dimensions[get_column_letter(col)].width = width
            
            wb.save(filepath)
            return str(filepath)
            
        except ImportError:
            # 如果没有openpyxl，使用csv作为备选
            return self._export_to_csv(data, filename.replace(".xlsx", ".csv"))
    
    def export_complaint_records(self, records: List[Dict], filename: str = None) -> str:
        """导出投诉记录到Excel
        
        Args:
            records: 投诉记录列表
            filename: 输出文件名
            
        Returns:
            导出文件路径
        """
        if filename is None:
            filename = f"投诉记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        filepath = self.output_dir / filename
        
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
            
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "投诉记录"
            
            # 设置表头
            headers = ["序号", "投诉时间", "平台", "投诉渠道", "投诉分类",
                      "投诉单号", "状态", "原文链接", "投诉文案"]
            
            header_font = Font(bold=True, size=12, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center")
            
            # 写入数据
            status_colors = {
                "pending": "FFC000",
                "submitted": "4472C4",
                "processing": "70AD47",
                "resolved": "00B050",
                "failed": "FF0000"
            }
            
            for idx, record in enumerate(records, 1):
                row = idx + 1
                ws.cell(row=row, column=1, value=idx)
                ws.cell(row=row, column=2, value=record.get("complaint_time", ""))
                ws.cell(row=row, column=3, value=record.get("platform", ""))
                ws.cell(row=row, column=4, value=record.get("channel", ""))
                ws.cell(row=row, column=5, value=record.get("category", ""))
                ws.cell(row=row, column=6, value=record.get("complaint_number", ""))
                
                status = record.get("status", "pending")
                status_cell = ws.cell(row=row, column=7, value=status)
                if status in status_colors:
                    status_cell.font = Font(color=status_colors[status], bold=True)
                
                ws.cell(row=row, column=8, value=record.get("url", ""))
                ws.cell(row=row, column=9, value=record.get("complaint_text", "")[:200])
            
            # 调整列宽
            col_widths = [8, 20, 12, 15, 15, 20, 12, 50, 60]
            for col, width in enumerate(col_widths, 1):
                ws.column_dimensions[get_column_letter(col)].width = width
            
            wb.save(filepath)
            return str(filepath)
            
        except ImportError:
            return self._export_to_csv(records, filename.replace(".xlsx", ".csv"))
    
    def export_spread_analysis(self, spread_data: Dict, filename: str = None) -> str:
        """导出传播分析数据到Excel
        
        Args:
            spread_data: 传播分析数据
            filename: 输出文件名
            
        Returns:
            导出文件路径
        """
        if filename is None:
            filename = f"传播分析_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        filepath = self.output_dir / filename
        
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
            from openpyxl.chart import BarChart, PieChart, Reference
            
            wb = openpyxl.Workbook()
            
            # 传播概览表
            ws_overview = wb.active
            ws_overview.title = "传播概览"
            
            header_font = Font(bold=True, size=12, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            
            overview_data = [
                ["指标", "数值"],
                ["原始舆情数", spread_data.get("total_originals", 0)],
                ["转载总数", spread_data.get("total_reposts", 0)],
                ["演绎总数", spread_data.get("total_derivations", 0)],
                ["高风险演绎", spread_data.get("high_risk_derivations", 0)],
                ["涉及平台数", len(spread_data.get("platform_distribution", {}))]
            ]
            
            for row_idx, row_data in enumerate(overview_data, 1):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws_overview.cell(row=row_idx, column=col_idx, value=value)
                    if row_idx == 1:
                        cell.font = header_font
                        cell.fill = header_fill
            
            # 平台分布表
            ws_platform = wb.create_sheet("平台分布")
            
            platform_dist = spread_data.get("platform_distribution", {})
            platform_headers = ["平台", "数量", "占比"]
            
            for col, header in enumerate(platform_headers, 1):
                cell = ws_platform.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
            
            total = sum(platform_dist.values())
            for idx, (platform, count) in enumerate(platform_dist.items(), 2):
                ws_platform.cell(row=idx, column=1, value=platform)
                ws_platform.cell(row=idx, column=2, value=count)
                ws_platform.cell(row=idx, column=3, value=f"{count/total:.1%}" if total > 0 else "0%")
            
            # 添加柱状图
            if platform_dist:
                chart = BarChart()
                chart.title = "平台传播分布"
                chart.y_axis.title = "数量"
                chart.x_axis.title = "平台"
                
                data_ref = Reference(ws_platform, min_col=2, min_row=1, 
                                   max_row=len(platform_dist) + 1)
                cats_ref = Reference(ws_platform, min_col=1, min_row=2, 
                                   max_row=len(platform_dist) + 1)
                
                chart.add_data(data_ref, titles_from_data=True)
                chart.set_categories(cats_ref)
                
                ws_platform.add_chart(chart, "E2")
            
            # 调整列宽
            for ws in [ws_overview, ws_platform]:
                for col in range(1, 4):
                    ws.column_dimensions[get_column_letter(col)].width = 20
            
            wb.save(filepath)
            return str(filepath)
            
        except ImportError:
            return self._export_to_csv(spread_data, filename.replace(".xlsx", ".csv"))
    
    def _export_to_csv(self, data: Any, filename: str) -> str:
        """导出为CSV格式（备选方案）"""
        import csv
        
        filepath = self.output_dir / filename
        
        if isinstance(data, list) and len(data) > 0:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
        elif isinstance(data, dict):
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                for key, value in data.items():
                    writer.writerow([key, value])
        
        return str(filepath)


class WordExporter:
    """Word导出器 - 生成专业的Word报告"""
    
    def __init__(self, output_dir: str = "data/exports"):
        """初始化导出器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_sentiment_report(self, report_data: Dict, filename: str = None) -> str:
        """导出舆情分析报告到Word
        
        Args:
            report_data: 报告数据
            filename: 输出文件名
            
        Returns:
            导出文件路径
        """
        if filename is None:
            filename = f"舆情分析报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        
        filepath = self.output_dir / filename
        
        try:
            from docx import Document
            from docx.shared import Inches, Pt, Cm, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.enum.table import WD_TABLE_ALIGNMENT
            
            doc = Document()
            
            # 设置默认字体
            style = doc.styles['Normal']
            font = style.font
            font.name = '微软雅黑'
            font.size = Pt(11)
            
            # 标题
            title = doc.add_heading('舆情分析报告', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # 报告信息
            doc.add_paragraph(f'报告生成时间：{datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")}')
            doc.add_paragraph('')
            
            # 一、概述
            doc.add_heading('一、概述', level=1)
            
            overview = report_data.get("overview", {})
            doc.add_paragraph(f'本报告共监控舆情 {overview.get("total", 0)} 条，'
                            f'其中负面舆情 {overview.get("negative", 0)} 条，'
                            f'占比 {overview.get("negative_rate", "0%")}。')
            
            # 二、平台分布
            doc.add_heading('二、平台分布', level=1)
            
            platform_dist = report_data.get("platform_distribution", {})
            if platform_dist:
                table = doc.add_table(rows=1, cols=3)
                table.style = 'Table Grid'
                table.alignment = WD_TABLE_ALIGNMENT.CENTER
                
                # 表头
                header_cells = table.rows[0].cells
                header_cells[0].text = '平台'
                header_cells[1].text = '数量'
                header_cells[2].text = '占比'
                
                # 设置表头样式
                for cell in header_cells:
                    for paragraph in cell.paragraphs:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        for run in paragraph.runs:
                            run.bold = True
                
                # 数据行
                total = sum(platform_dist.values())
                for platform, count in platform_dist.items():
                    row_cells = table.add_row().cells
                    row_cells[0].text = platform
                    row_cells[1].text = str(count)
                    row_cells[2].text = f"{count/total:.1%}" if total > 0 else "0%"
            
            # 三、负面舆情详情
            doc.add_heading('三、负面舆情详情', level=1)
            
            negative_items = report_data.get("negative_items", [])
            if negative_items:
                for idx, item in enumerate(negative_items[:10], 1):
                    doc.add_paragraph(f'{idx}. {item.get("title", "无标题")}', style='List Number')
                    doc.add_paragraph(f'   平台：{item.get("platform", "")} | '
                                    f'作者：{item.get("author", "")} | '
                                    f'时间：{item.get("publish_time", "")}')
                    doc.add_paragraph(f'   链接：{item.get("url", "")}')
                    doc.add_paragraph('')
            
            # 四、投诉处理情况
            doc.add_heading('四、投诉处理情况', level=1)
            
            complaint_stats = report_data.get("complaint_stats", {})
            doc.add_paragraph(f'共发起投诉 {complaint_stats.get("total", 0)} 次，'
                            f'成功删除 {complaint_stats.get("success", 0)} 条，'
                            f'成功率 {complaint_stats.get("success_rate", "0%")}。')
            
            # 五、风险评估
            doc.add_heading('五、风险评估', level=1)
            
            risk_level = report_data.get("risk_level", "low")
            risk_desc = {
                "critical": "极高风险：需立即采取危机公关措施",
                "high": "高风险：建议尽快处理",
                "medium": "中等风险：需持续关注",
                "low": "低风险：按常规流程处理"
            }
            
            p = doc.add_paragraph()
            run = p.add_run(f'风险等级：{risk_level}')
            run.bold = True
            if risk_level in ["critical", "high"]:
                run.font.color.rgb = RGBColor(255, 0, 0)
            
            doc.add_paragraph(risk_desc.get(risk_level, "未知"))
            
            # 六、建议措施
            doc.add_heading('六、建议措施', level=1)
            
            suggestions = report_data.get("suggestions", [
                "1. 持续监控舆情动态",
                "2. 及时处理负面舆情",
                "3. 建立危机公关预案"
            ])
            
            for suggestion in suggestions:
                doc.add_paragraph(suggestion, style='List Bullet')
            
            doc.save(filepath)
            return str(filepath)
            
        except ImportError:
            # 如果没有python-docx，使用纯文本格式
            return self._export_to_text(report_data, filename.replace(".docx", ".txt"))
    
    def export_archive_report(self, archive_data: Dict, filename: str = None) -> str:
        """导出存档报告到Word
        
        Args:
            archive_data: 存档数据
            filename: 输出文件名
            
        Returns:
            导出文件路径
        """
        if filename is None:
            filename = f"存档报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        
        filepath = self.output_dir / filename
        
        try:
            from docx import Document
            from docx.shared import Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            
            doc = Document()
            
            # 设置字体
            style = doc.styles['Normal']
            style.font.name = '微软雅黑'
            style.font.size = Pt(11)
            
            # 标题
            title = doc.add_heading('舆情处理存档报告', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # 基本信息
            doc.add_heading('一、基本信息', level=1)
            
            info_table = doc.add_table(rows=6, cols=2)
            info_table.style = 'Table Grid'
            
            info_items = [
                ("存档ID", archive_data.get("archive_id", "")),
                ("创建时间", archive_data.get("created_at", "")),
                ("当前状态", archive_data.get("status", "")),
                ("来源平台", archive_data.get("original_platform", "")),
                ("投诉渠道", archive_data.get("complaint_channel", "")),
                ("投诉单号", archive_data.get("complaint_number", ""))
            ]
            
            for idx, (label, value) in enumerate(info_items):
                info_table.rows[idx].cells[0].text = label
                info_table.rows[idx].cells[1].text = str(value)
            
            # 原始舆情
            doc.add_heading('二、原始舆情', level=1)
            
            doc.add_paragraph(f'标题：{archive_data.get("original_title", "")}')
            doc.add_paragraph(f'链接：{archive_data.get("original_url", "")}')
            doc.add_paragraph(f'内容摘要：{archive_data.get("original_content", "")[:500]}')
            
            # 处理过程
            doc.add_heading('三、处理过程', level=1)
            
            timeline = archive_data.get("timeline", [])
            if timeline:
                for event in timeline:
                    doc.add_paragraph(f'• {event.get("action_time", "")}: {event.get("action_detail", "")}')
            
            # 处理结果
            doc.add_heading('四、处理结果', level=1)
            
            success = archive_data.get("takedown_success", False)
            result_text = "成功删除" if success else "未成功删除"
            doc.add_paragraph(f'处理结果：{result_text}')
            doc.add_paragraph(f'删除时间：{archive_data.get("takedown_time", "N/A")}')
            
            # 复盘总结
            doc.add_heading('五、复盘总结', level=1)
            
            doc.add_paragraph('经验教训：')
            doc.add_paragraph(archive_data.get("lessons_learned", "暂无"))
            
            doc.add_paragraph('遇到问题：')
            doc.add_paragraph(archive_data.get("problems_encountered", "暂无"))
            
            doc.add_paragraph('改进建议：')
            doc.add_paragraph(archive_data.get("improvement_suggestions", "暂无"))
            
            doc.save(filepath)
            return str(filepath)
            
        except ImportError:
            return self._export_to_text(archive_data, filename.replace(".docx", ".txt"))
    
    def _export_to_text(self, data: Dict, filename: str) -> str:
        """导出为纯文本格式（备选方案）"""
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("舆情分析报告\n")
            f.write("=" * 50 + "\n\n")
            
            for key, value in data.items():
                if isinstance(value, dict):
                    f.write(f"{key}:\n")
                    for k, v in value.items():
                        f.write(f"  {k}: {v}\n")
                elif isinstance(value, list):
                    f.write(f"{key}:\n")
                    for item in value:
                        f.write(f"  - {item}\n")
                else:
                    f.write(f"{key}: {value}\n")
                f.write("\n")
        
        return str(filepath)


class ChartGenerator:
    """图表生成器 - 生成统计图表
    
    支持的图表类型：
    - 情感分布饼图 (sentiment_pie)
    - 平台分布柱状图 (platform_bar)
    - 时间趋势图 (timeline_line)
    - 风险等级分布图 (risk_level_bar)
    - 传播链路图 (spread_network)
    - 热词云图 (wordcloud)
    """
    
    def __init__(self, output_dir: str = "data/exports/charts"):
        """初始化图表生成器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        # 中文字体列表
        self._chinese_fonts = ['SimHei', 'Microsoft YaHei', 'STHeiti', 'WenQuanYi Micro Hei', 'Arial Unicode MS']
        self._setup_matplotlib()
    
    def _setup_matplotlib(self):
        """初始化 matplotlib 中文字体设置"""
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import matplotlib.font_manager as fm
            
            # 检测可用的中文字体
            available_fonts = set(f.name for f in fm.fontManager.ttflist)
            chosen_font = None
            for font in self._chinese_fonts:
                if font in available_fonts:
                    chosen_font = font
                    break
            
            if chosen_font:
                plt.rcParams['font.sans-serif'] = [chosen_font] + self._chinese_fonts
            else:
                plt.rcParams['font.sans-serif'] = self._chinese_fonts
            plt.rcParams['axes.unicode_minus'] = False
            
            logger.info(f"matplotlib 中文字体设置完成: {chosen_font or '使用默认'}")
        except Exception as e:
            logger.warning(f"matplotlib 初始化失败: {e}")
    
    def generate_sentiment_pie(self, sentiment_data: Dict, filename: str = None) -> str:
        """生成情感分布饼图
        
        Args:
            sentiment_data: 情感分布数据 {"positive": 10, "negative": 5, "neutral": 20}
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"情感分布_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            
            labels = ['正面', '负面', '中性']
            sizes = [
                sentiment_data.get("positive", 0),
                sentiment_data.get("negative", 0),
                sentiment_data.get("neutral", 0)
            ]
            colors = ['#00B050', '#FF0000', '#FFC000']
            
            fig, ax = plt.subplots(figsize=(8, 6))
            wedges, texts, autotexts = ax.pie(
                sizes, 
                labels=labels, 
                colors=colors, 
                autopct='%1.1f%%', 
                startangle=90,
                pctdistance=0.85
            )
            
            # 设置字体大小
            for text in texts:
                text.set_size(12)
            for autotext in autotexts:
                autotext.set_size(10)
                autotext.set_color('white')
            
            ax.set_title('舆情情感分布', fontsize=14, fontweight='bold')
            
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"情感分布饼图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 未安装，无法生成图表")
            return None
        except Exception as e:
            logger.error(f"生成情感分布饼图失败: {e}")
            return None
    
    def generate_platform_bar(self, platform_data: Dict, filename: str = None) -> str:
        """生成平台分布柱状图
        
        Args:
            platform_data: 平台分布数据 {"微博": 10, "知乎": 5, ...}
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"平台分布_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            
            platforms = list(platform_data.keys())
            counts = list(platform_data.values())
            
            fig, ax = plt.subplots(figsize=(10, 6))
            bars = ax.bar(platforms, counts, color='#4472C4', edgecolor='white', linewidth=0.5)
            
            # 添加数值标签
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height)}', ha='center', va='bottom', fontsize=10)
            
            ax.set_xlabel('平台', fontsize=12)
            ax.set_ylabel('数量', fontsize=12)
            ax.set_title('舆情平台分布', fontsize=14, fontweight='bold')
            ax.grid(axis='y', alpha=0.3)
            
            plt.xticks(rotation=45, ha='right', fontsize=10)
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"平台分布柱状图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 未安装，无法生成图表")
            return None
        except Exception as e:
            logger.error(f"生成平台分布柱状图失败: {e}")
            return None
    
    def generate_timeline_chart(self, timeline_data: List[Dict], filename: str = None) -> str:
        """生成时间趋势图
        
        Args:
            timeline_data: 时间序列数据 [{"date": "2026-09-01", "count": 10}, ...]
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"时间趋势_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            
            dates = [item.get("date", "") for item in timeline_data]
            counts = [item.get("count", 0) for item in timeline_data]
            
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.plot(dates, counts, marker='o', linewidth=2, markersize=6, color='#4472C4', 
                   markerfacecolor='#FF6B6B', markeredgecolor='white', markeredgewidth=1.5)
            ax.fill_between(dates, counts, alpha=0.3, color='#4472C4')
            
            # 添加数值标签
            for i, (date, count) in enumerate(zip(dates, counts)):
                ax.annotate(f'{count}', (date, count), textcoords="offset points", 
                           xytext=(0, 10), ha='center', fontsize=9)
            
            ax.set_xlabel('日期', fontsize=12)
            ax.set_ylabel('舆情数量', fontsize=12)
            ax.set_title('舆情时间趋势', fontsize=14, fontweight='bold')
            
            plt.xticks(rotation=45, ha='right', fontsize=10)
            plt.grid(True, linestyle='--', alpha=0.7)
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"时间趋势图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 未安装，无法生成图表")
            return None
        except Exception as e:
            logger.error(f"生成时间趋势图失败: {e}")
            return None
    
    def generate_risk_level_bar(self, risk_data: Dict, filename: str = None) -> str:
        """生成风险等级分布图
        
        Args:
            risk_data: 风险等级数据 {"critical": 5, "high": 10, "medium": 20, "low": 30}
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"风险等级分布_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            
            # 风险等级映射
            risk_mapping = {
                'critical': '极高风险',
                'high': '高风险',
                'medium': '中等风险',
                'low': '低风险'
            }
            
            colors_mapping = {
                'critical': '#FF0000',
                'high': '#FF6B6B',
                'medium': '#FFC000',
                'low': '#00B050'
            }
            
            levels = []
            counts = []
            colors = []
            
            for level in ['critical', 'high', 'medium', 'low']:
                count = risk_data.get(level, 0)
                if count > 0:
                    levels.append(risk_mapping.get(level, level))
                    counts.append(count)
                    colors.append(colors_mapping.get(level, '#888888'))
            
            if not levels:
                logger.warning("无风险等级数据")
                return None
            
            fig, ax = plt.subplots(figsize=(10, 6))
            bars = ax.bar(levels, counts, color=colors, edgecolor='white', linewidth=0.5)
            
            # 添加数值标签
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height)}', ha='center', va='bottom', fontsize=10)
            
            ax.set_xlabel('风险等级', fontsize=12)
            ax.set_ylabel('舆情数量', fontsize=12)
            ax.set_title('风险等级分布', fontsize=14, fontweight='bold')
            ax.grid(axis='y', alpha=0.3)
            
            plt.xticks(fontsize=10)
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"风险等级分布图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 未安装，无法生成图表")
            return None
        except Exception as e:
            logger.error(f"生成风险等级分布图失败: {e}")
            return None
    
    def generate_severity_heatmap(self, severity_data: Dict, filename: str = None) -> str:
        """生成严重程度热力图
        
        Args:
            severity_data: 严重程度数据 {"严重": 10, "一般": 20, "轻微": 30}
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"严重程度热力图_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import numpy as np
            
            labels = list(severity_data.keys())
            values = list(severity_data.values())
            
            if not labels:
                logger.warning("无严重程度数据")
                return None
            
            # 创建热力图数据
            data = np.array(values).reshape(1, -1)
            
            fig, ax = plt.subplots(figsize=(12, 3))
            im = ax.imshow(data, cmap='YlOrRd', aspect='auto')
            
            # 设置标签
            ax.set_xticks(np.arange(len(labels)))
            ax.set_yticks([])
            ax.set_xticklabels(labels, fontsize=11)
            
            # 添加数值
            for i in range(len(labels)):
                ax.text(i, 0, f'{values[i]}', ha='center', va='center', 
                       color='white' if values[i] > max(values) * 0.5 else 'black',
                       fontsize=12, fontweight='bold')
            
            ax.set_title('舆情严重程度分布', fontsize=14, fontweight='bold')
            plt.colorbar(im, ax=ax, shrink=0.8)
            
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"严重程度热力图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 未安装，无法生成图表")
            return None
        except Exception as e:
            logger.error(f"生成严重程度热力图失败: {e}")
            return None
    
    def generate_spread_network(self, spread_data: Dict, filename: str = None) -> str:
        """生成传播链路图
        
        Args:
            spread_data: 传播数据
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"传播链路图_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import numpy as np
            
            # 简化的传播链路图 - 使用平台分布
            platform_dist = spread_data.get("platform_distribution", {})
            if not platform_dist:
                logger.warning("无传播数据")
                return None
            
            platforms = list(platform_dist.keys())
            counts = list(platform_dist.values())
            total = sum(counts)
            
            # 计算占比
            percentages = [count / total * 100 if total > 0 else 0 for count in counts]
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            # 创建环形图
            wedges, texts, autotexts = ax.pie(
                percentages,
                labels=platforms,
                autopct='%1.1f%%',
                startangle=90,
                pctdistance=0.85,
                colors=plt.cm.Set3(np.linspace(0, 1, len(platforms)))
            )
            
            # 设置字体
            for text in texts:
                text.set_size(11)
            for autotext in autotexts:
                autotext.set_size(9)
                autotext.set_color('white')
            
            # 添加中心文字
            centre_circle = plt.Circle((0, 0), 0.70, fc='white')
            ax.add_artist(centre_circle)
            ax.text(0, 0, f'总计\n{total}', ha='center', va='center', fontsize=14, fontweight='bold')
            
            ax.set_title('舆情传播平台分布', fontsize=14, fontweight='bold')
            
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"传播链路图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 未安装，无法生成图表")
            return None
        except Exception as e:
            logger.error(f"生成传播链路图失败: {e}")
            return None
    
    def generate_wordcloud(self, keywords_data: Dict[str, int], filename: str = None) -> str:
        """生成热词云图
        
        Args:
            keywords_data: 关键词频率数据 {"关键词1": 10, "关键词2": 5, ...}
            filename: 输出文件名
            
        Returns:
            图表文件路径
        """
        if filename is None:
            filename = f"热词云图_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = self.output_dir / filename
        
        try:
            # 尝试导入 wordcloud
            try:
                from wordcloud import WordCloud
            except ImportError:
                logger.warning("wordcloud 未安装，无法生成词云图。请运行: pip install wordcloud")
                return None
            
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            
            if not keywords_data:
                logger.warning("无关键词数据")
                return None
            
            # 尝试加载中文字体
            font_path = None
            import matplotlib.font_manager as fm
            for font_name in self._chinese_fonts:
                try:
                    font_path = fm.findfont(fm.FontProperties(family=font_name))
                    if font_path:
                        break
                except:
                    continue
            
            # 生成词云
            wordcloud = WordCloud(
                font_path=font_path,
                width=1200,
                height=800,
                background_color='white',
                max_words=100,
                max_font_size=100,
                min_font_size=10,
                colormap='viridis',
                prefer_horizontal=0.7
            ).generate_from_frequencies(keywords_data)
            
            fig, ax = plt.subplots(figsize=(14, 10))
            ax.imshow(wordcloud, interpolation='bilinear')
            ax.axis('off')
            ax.set_title('舆情热词云图', fontsize=16, fontweight='bold', pad=20)
            
            plt.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close()
            
            logger.info(f"热词云图生成成功: {filepath}")
            return str(filepath)
            
        except ImportError:
            logger.warning("matplotlib 或 wordcloud 未安装")
            return None
        except Exception as e:
            logger.error(f"生成热词云图失败: {e}")
            return None
    
    def generate_all_charts(self, sentiment_data: Dict = None,
                           platform_data: Dict = None,
                           timeline_data: List[Dict] = None,
                           risk_data: Dict = None,
                           severity_data: Dict = None,
                           spread_data: Dict = None,
                           keywords_data: Dict = None) -> Dict[str, str]:
        """生成所有图表
        
        Args:
            sentiment_data: 情感分布数据
            platform_data: 平台分布数据
            timeline_data: 时间序列数据
            risk_data: 风险等级数据
            severity_data: 严重程度数据
            spread_data: 传播数据
            keywords_data: 关键词频率数据
            
        Returns:
            {图表类型: 文件路径}
        """
        results = {}
        
        if sentiment_data:
            path = self.generate_sentiment_pie(sentiment_data)
            if path:
                results['sentiment_pie'] = path
        
        if platform_data:
            path = self.generate_platform_bar(platform_data)
            if path:
                results['platform_bar'] = path
        
        if timeline_data:
            path = self.generate_timeline_chart(timeline_data)
            if path:
                results['timeline_line'] = path
        
        if risk_data:
            path = self.generate_risk_level_bar(risk_data)
            if path:
                results['risk_level_bar'] = path
        
        if severity_data:
            path = self.generate_severity_heatmap(severity_data)
            if path:
                results['severity_heatmap'] = path
        
        if spread_data:
            path = self.generate_spread_network(spread_data)
            if path:
                results['spread_network'] = path
        
        if keywords_data:
            path = self.generate_wordcloud(keywords_data)
            if path:
                results['wordcloud'] = path
        
        logger.info(f"图表生成完成，共 {len(results)} 张图表")
        return results
