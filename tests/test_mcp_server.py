"""
mcp_server 测试 - JSON-RPC 协议层 + 工具注册与执行（不出网）
"""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import mcp_server
import scan_pipeline


def rpc(method, params=None, req_id=1):
    """构造请求并返回响应"""
    return mcp_server.handle_request({
        "jsonrpc": "2.0", "id": req_id,
        "method": method, "params": params or {},
    })


def call_tool(name, arguments=None):
    resp = rpc("tools/call", {"name": name, "arguments": arguments or {}})
    payload = json.loads(resp["result"]["content"][0]["text"])
    return resp["result"], payload


class TestProtocol(unittest.TestCase):
    """JSON-RPC 协议层"""

    def test_initialize(self):
        resp = rpc("initialize")
        self.assertEqual(resp["result"]["serverInfo"]["version"], "3.0.0")
        self.assertIn("protocolVersion", resp["result"])

    def test_tools_list_has_20_tools(self):
        resp = rpc("tools/list")
        tools = resp["result"]["tools"]
        self.assertEqual(len(tools), 20)
        for t in tools:
            self.assertIn("name", t)
            self.assertIn("description", t)
            self.assertIn("inputSchema", t)

    def test_tool_names_unique(self):
        resp = rpc("tools/list")
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertEqual(len(names), len(set(names)))

    def test_notification_no_reply(self):
        resp = rpc("notifications/initialized", req_id=None)
        self.assertEqual(resp, {})

    def test_unknown_method(self):
        resp = rpc("no/such/method")
        self.assertEqual(resp["error"]["code"], -32601)

    def test_serve_line_loop(self):
        lines = "\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            "not json",
            "",
        ]) + "\n"
        out = io.StringIO()
        mcp_server.serve(io.StringIO(lines), out)
        responses = [json.loads(l) for l in out.getvalue().strip().splitlines()]
        # initialize 回包 + 坏 JSON parse error；notification 不回包
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"],
                         "negative-sentiment-monitor")
        self.assertEqual(responses[1]["error"]["code"], -32700)


class TestToolExecution(unittest.TestCase):
    """工具执行（数据目录隔离到临时目录）"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "data"))
        self._orig_data_dir = scan_pipeline.DATA_DIR
        self._patcher = mock.patch.object(scan_pipeline, "DATA_DIR",
                                          Path(self.tmp))
        self._patcher.start()

    def tearDown(self):
        self._patcher.stop()
        scan_pipeline.DATA_DIR = self._orig_data_dir

    def test_add_and_list_monitor(self):
        _, p1 = call_tool("add_monitor", {
            "name": "MCP测试公司", "keywords": ["MCP测试"]})
        self.assertTrue(p1["ok"])
        _, p2 = call_tool("list_monitors", {})
        self.assertEqual(p2["count"], 1)
        self.assertEqual(p2["monitors"][0]["name"], "MCP测试公司")

    def test_remove_monitor(self):
        _, p1 = call_tool("add_monitor", {"name": "待删公司"})
        mid = p1["monitor"]["id"]
        _, p2 = call_tool("remove_monitor", {"monitor_id": mid})
        self.assertTrue(p2["ok"])

    def test_analyze_text(self):
        _, p = call_tool("analyze_text", {
            "text": "该公司涉嫌虚假宣传，多人投诉退款困难",
            "target_keywords": ["该公司"]})
        self.assertTrue(p["is_negative"])
        self.assertIn(p["severity"], ("normal", "serious", "urgent"))

    def test_get_platform_capabilities(self):
        _, p = call_tool("get_platform_capabilities", {})
        # v3.0: 45+ platforms
        self.assertGreaterEqual(len(p["platforms"]), 40)
        self.assertEqual(p["platforms"]["wechat"]["mode"], "live")

    def test_get_status(self):
        _, p = call_tool("get_status", {})
        self.assertEqual(p["version"], "3.0.0")
        self.assertIn("db_stats", p)
        self.assertIn("cache", p)

    def test_list_schedules_empty(self):
        _, p = call_tool("list_schedules", {})
        self.assertEqual(p["count"], 0)

    def test_unknown_tool_is_error(self):
        resp = rpc("tools/call", {"name": "no_such_tool"})
        self.assertTrue(resp["result"]["isError"])

    def test_fact_check(self):
        _, p = call_tool("fact_check", {
            "content": "该公司去年营收10亿元",
            "company_data": {"revenue": "5亿元"}})
        self.assertIn("errors", p)
        self.assertIn("confidence", p)

    def test_get_negatives_empty(self):
        _, p = call_tool("get_negatives", {})
        self.assertEqual(p["count"], 0)

    def test_generate_complaint_missing_item(self):
        resp = rpc("tools/call", {
            "name": "generate_complaint",
            "arguments": {"negative_item_id": 99999}})
        self.assertTrue(resp["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
