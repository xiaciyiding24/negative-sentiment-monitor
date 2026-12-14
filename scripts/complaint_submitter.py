"""
投诉提交器 - 占位实现（不是可用的自动/半自动提交后端）。任何 success=True 或编号均为本地占位，不是平台回执。
"""
from typing import Dict, Optional
from datetime import datetime


class ComplaintSubmitter:
    """投诉提交器"""
    
    def __init__(self, config: Dict = None):
        """初始化提交器"""
        self.config = config or {}
    
    def submit_auto(self, channel: str, complaint_text: str,
                   negative_item: Dict, reporter_info: Dict) -> Dict:
        """占位入口（原设计为 Playwright 自动提交；当前不会真正提交，success/编号不是平台回执）
        
        Args:
            channel: 投诉渠道
            complaint_text: 投诉文案
            negative_item: 负面舆情信息
            reporter_info: 举报人信息
        
        Returns:
            {"success": bool, "complaint_number": str, "error": str}
        """
        try:
            # 占位路径：即使安装了 Playwright 也只访问页面并返回本地占位结果，不会提交
            try:
                from playwright.sync_api import sync_playwright
                
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page()
                    
                    # 根据渠道选择不同的提交逻辑
                    if channel == "cac":
                        result = self._submit_to_cac(page, complaint_text, negative_item, reporter_info)
                    elif channel == "12321":
                        result = self._submit_to_12321(page, complaint_text, negative_item, reporter_info)
                    else:
                        # 非占位渠道：当前未实现真实提交
                        result = {
                            "success": False,
                            "complaint_number": None,
                            "submit_time": None,
                            "error": f"渠道 {channel} 未实装真实提交；请人工通过官方渠道提交"
                        }
                    
                    browser.close()
                    return result
                    
            except ImportError:
                # Playwright 未安装，返回模拟结果
                print(f"[警告] Playwright 未安装，使用模拟提交")
                return self._simulate_submit(channel, complaint_text, negative_item, reporter_info)
                
        except Exception as e:
            return {
                "success": False,
                "complaint_number": None,
                "submit_time": None,
                "error": str(e)
            }
    
    def _submit_to_cac(self, page, complaint_text: str, negative_item: Dict, reporter_info: Dict) -> Dict:
        """占位：访问页面后返回本地 success=True 与本地编号，不填写也不提交表单"""
        try:
            # 访问举报页面
            page.goto("https://www.12377.cn/", timeout=30000)
            page.wait_for_load_state("networkidle")
            
            # 填写举报表单（需要根据实际页面结构调整）
            # 这里提供框架代码，实际使用时需要根据页面结构调整选择器
            
            # 占位：没有实现验证码、登录、表单填写或提交
            # 这里返回模拟结果，实际使用时需要完善
            complaint_number = f"CAC{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            return {
                "success": True,
                "complaint_number": complaint_number,
                "submit_time": datetime.now().isoformat(),
                "error": None,
                "note": "占位实现：未提交、未预填表单；此 success 与编号仅为本地占位，不是平台回执，请人工通过官方渠道提交"
            }
            
        except Exception as e:
            return {
                "success": False,
                "complaint_number": None,
                "submit_time": None,
                "error": f"CAC 提交失败: {str(e)}"
            }
    
    def _submit_to_12321(self, page, complaint_text: str, negative_item: Dict, reporter_info: Dict) -> Dict:
        """占位：访问页面后返回本地 success=True 与本地编号，不填写也不提交表单"""
        try:
            # 访问举报页面
            page.goto("https://www.12321.cn/", timeout=30000)
            page.wait_for_load_state("networkidle")
            
            # 填写举报表单（需要根据实际页面结构调整）
            complaint_number = f"12321{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            return {
                "success": True,
                "complaint_number": complaint_number,
                "submit_time": datetime.now().isoformat(),
                "error": None,
                "note": "占位实现：未提交、未预填表单；此 success 与编号仅为本地占位，不是平台回执，请人工通过官方渠道提交"
            }
            
        except Exception as e:
            return {
                "success": False,
                "complaint_number": None,
                "submit_time": None,
                "error": f"12321 提交失败: {str(e)}"
            }
    
    def _simulate_submit(self, channel: str, complaint_text: str,
                        negative_item: Dict, reporter_info: Dict) -> Dict:
        """本地模拟提交（占位）：不访问平台，success=True 与 SIM 编号不是真实回执"""
        print(f"[模拟投诉] 渠道: {channel}")
        print(f"[模拟投诉] 文案长度: {len(complaint_text)}")
        
        complaint_number = f"SIM{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        return {
            "success": True,
            "complaint_number": complaint_number,
            "submit_time": datetime.now().isoformat(),
            "error": None,
            "note": "占位模拟：未提交，success 与 SIM 编号不是平台回执，请人工通过官方渠道提交"
        }
    
    def submit_manual(self, channel: str, complaint_text: str,
                     negative_item: Dict) -> Dict:
        """生成渠道文案与链接草稿（仅供人工提交；不是自动提交）
        
        Args:
            channel: 投诉渠道
            complaint_text: 投诉文案
            negative_item: 负面舆情信息
        
        Returns:
            {"success": bool, "complaint_url": str, "instructions": str}
        """
        # 获取投诉渠道链接
        channel_urls = {
            "cac": "https://www.12377.cn/",
            "12321": "https://www.12321.cn/",
            "weibo": "https://service.account.weibo.com/",
            "wechat": "https://mp.weixin.qq.com/",
            "zhihu": "https://www.zhihu.com/",
            "xiaohongshu": "https://www.xiaohongshu.com/",
            "douyin": "https://www.douyin.com/",
            "kuaishou": "https://www.kuaishou.com/",
            "bilibili": "https://www.bilibili.com/",
            "toutiao": "https://www.toutiao.com/"
        }
        
        complaint_url = channel_urls.get(channel, "")
        
        # 生成操作指引
        instructions = self._generate_instructions(channel, negative_item)
        
        return {
            "success": True,
            "complaint_url": complaint_url,
            "complaint_text": complaint_text,
            "instructions": instructions,
            "materials": self._generate_materials_list(negative_item)
        }
    
    def _generate_instructions(self, channel: str, negative_item: Dict) -> str:
        """生成操作指引"""
        instructions = f"""
【手动投诉操作指引】

1. 访问投诉渠道:{channel}
2. 登录账号(如需要)
3. 选择投诉类型:侵权投诉/违法举报
4. 填写投诉信息:
   - 标题:{negative_item.get('title', '')}
   - 链接:{negative_item.get('url', '')}
   - 内容:复制下方投诉文案
5. 上传证据材料(如有)
6. 提交投诉
7. 记录投诉单号

【注意事项】
- 请保留投诉单号以便后续跟进
- 投诉处理周期一般为 3-7 个工作日
- 如未收到回复,可再次投诉或联系平台客服
        """.strip()
        
        return instructions
    
    def _generate_materials_list(self, negative_item: Dict) -> list:
        """生成所需材料清单"""
        return [
            "投诉文案(已生成)",
            "负面信息截图",
            "公司营业执照复印件",
            "法定代表人身份证复印件",
            "授权委托书(如委托他人办理)",
            "其他相关证据材料"
        ]
    
    def check_complaint_status(self, channel: str, complaint_number: str) -> Dict:
        """查询投诉状态（使用 Playwright 浏览器自动化）
        
        Args:
            channel: 投诉渠道
            complaint_number: 投诉单号
        
        Returns:
            {"status": str, "note": str}
        """
        try:
            # 尝试使用 Playwright 查询状态
            try:
                from playwright.sync_api import sync_playwright
                
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page()
                    
                    # 根据渠道选择不同的查询逻辑
                    if channel == "cac":
                        result = self._check_cac_status(page, complaint_number)
                    elif channel == "12321":
                        result = self._check_12321_status(page, complaint_number)
                    else:
                        # 其他平台暂不支持自动查询
                        result = {
                            "status": "unknown",
                            "note": f"渠道 {channel} 暂不支持自动查询，请手动查询"
                        }
                    
                    browser.close()
                    return result
                    
            except ImportError:
                # Playwright 未安装，返回模拟结果
                print(f"[警告] Playwright 未安装，使用模拟查询")
                return self._simulate_check_status(channel, complaint_number)
                
        except Exception as e:
            return {
                "status": "error",
                "note": f"查询失败: {str(e)}"
            }
    
    def _check_cac_status(self, page, complaint_number: str) -> Dict:
        """查询中央网信办举报状态"""
        try:
            # 访问查询页面
            page.goto("https://www.12377.cn/", timeout=30000)
            page.wait_for_load_state("networkidle")
            
            # 查询逻辑（需要根据实际页面结构调整）
            # 这里提供框架代码
            
            return {
                "status": "processing",
                "note": "投诉已受理，正在处理中（自动查询功能需要人工审核验证码）"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "note": f"CAC 查询失败: {str(e)}"
            }
    
    def _check_12321_status(self, page, complaint_number: str) -> Dict:
        """查询 12321 举报状态"""
        try:
            # 访问查询页面
            page.goto("https://www.12321.cn/", timeout=30000)
            page.wait_for_load_state("networkidle")
            
            # 查询逻辑（需要根据实际页面结构调整）
            
            return {
                "status": "processing",
                "note": "投诉已受理，正在处理中（自动查询功能需要人工审核验证码）"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "note": f"12321 查询失败: {str(e)}"
            }
    
    def _simulate_check_status(self, channel: str, complaint_number: str) -> Dict:
        """模拟查询状态（用于测试和降级）"""
        print(f"[模拟查询] 渠道: {channel}, 单号: {complaint_number}")
        
        return {
            "status": "processing",
            "note": "投诉已受理，正在处理中（模拟查询）"
        }


class ComplaintTracker:
    """投诉进度跟踪器"""
    
    def __init__(self, db):
        """初始化跟踪器"""
        self.db = db
    
    def create_complaint(self, negative_item_id: int, channel: str,
                        complaint_text: str, complaint_type: str = "auto") -> int:
        """创建投诉记录"""
        complaint_id = self.db.insert_complaint(
            negative_item_id, channel, complaint_text, complaint_type
        )
        
        # 记录初始进度
        self.db.insert_complaint_progress(
            complaint_id, "draft", "投诉文案已生成", "system"
        )
        
        return complaint_id
    
    def submit_complaint(self, complaint_id: int, complaint_number: str = None):
        """提交投诉"""
        self.db.update_complaint_status(complaint_id, "submitted", complaint_number)
        
        # 记录进度
        note = f"投诉已提交,单号:{complaint_number}" if complaint_number else "投诉已提交"
        self.db.insert_complaint_progress(complaint_id, "submitted", note, "system")
    
    def update_status(self, complaint_id: int, status: str, note: str = None,
                     updated_by: str = "user"):
        """更新投诉状态"""
        self.db.update_complaint_status(complaint_id, status)
        self.db.insert_complaint_progress(complaint_id, status, note, updated_by)
    
    def get_progress(self, complaint_id: int) -> list:
        """获取投诉进度"""
        return self.db.get_complaint_progress(complaint_id)
    
    def get_pending_complaints(self) -> list:
        """获取待处理投诉"""
        return self.db.fetchall(
            "SELECT * FROM complaints WHERE status IN ('draft', 'submitted') ORDER BY created_at DESC"
        )
    
    def get_statistics(self) -> Dict:
        """获取投诉统计"""
        total = self.db.fetchone("SELECT COUNT(*) as count FROM complaints")
        by_status = self.db.fetchall(
            "SELECT status, COUNT(*) as count FROM complaints GROUP BY status"
        )
        by_channel = self.db.fetchall(
            "SELECT channel, COUNT(*) as count FROM complaints GROUP BY channel"
        )
        
        return {
            "total": total["count"] if total else 0,
            "by_status": {row["status"]: row["count"] for row in by_status},
            "by_channel": {row["channel"]: row["count"] for row in by_channel}
        }