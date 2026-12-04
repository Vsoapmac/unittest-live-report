# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : test_report_api.py
# @Software: VSCode
# @Description: 用例内写内容 API 测试

"""用例内写内容 API 测试

覆盖 live_report 的六个入口, 以及三种错误处理约定:
    - 用例之外调用只告警, 内容丢弃;
    - 图片 / 附件找不到时抛 FileNotFoundError;
    - span_html() 在用例之外也能安全调用.
"""

# ------------ standard library ------------
import base64
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# ------------ this package ------------
from unittest_live_report import LiveReport, live_report, read_report

# 1x1 的透明 PNG, 避免测试依赖仓库里的素材
_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _run(case_class, tmp, **options):
    """把单个用例类跑成一份报告, 返回 (用例 JSON, 卡片所在 HTML)"""
    suite = unittest.TestLoader().loadTestsFromTestCase(case_class)
    path = LiveReport(suite).report(report_dir=tmp, **options)
    data = read_report(path)
    return data["cases"][0], path.read_text(encoding="utf-8")


class TestLogApi(unittest.TestCase):
    """日志与标题 / 描述覆盖"""

    def test_log_lines_and_overrides(self):
        class Case(unittest.TestCase):
            def test_case(self):
                live_report.log("a", 1)
                live_report.log("multi\nline")
                live_report.log("styled", live_report.span_html("OK", bold=True, code=True))
                live_report.case_name("自定义标题")
                live_report.case_desc("自定义描述")

        with TemporaryDirectory() as tmp:
            case, html = _run(Case, tmp)
            self.assertEqual(case["name"], "自定义标题")
            self.assertEqual(case["desc"], "自定义描述")
            self.assertIn("自定义标题", html)
            self.assertIn("自定义描述", html)

        texts = [entry["text"] for entry in case["logs"]]
        self.assertEqual(texts, ["a 1", "multi", "line", "styled OK"])
        # 带样式的行多一个 html 字段, text 仍然是干净的
        styled = case["logs"][-1]
        self.assertIn("html", styled)
        self.assertIn('class="rpt-b rpt-code"', styled["html"])
        self.assertEqual(case["logs"][0].get("html"), None)

    def test_log_outside_case_warns(self):
        with self.assertWarns(UserWarning):
            live_report.log("dropped")

    def test_span_html_outside_case_is_safe(self):
        span = live_report.span_html("<b>", bold=True)
        self.assertEqual(span.html, '<span class="rpt-b">&lt;b&gt;</span>')
        self.assertEqual(span.text, "<b>")


class TestFilesApi(unittest.TestCase):
    """截图与附件"""

    def test_save_image_and_attach(self):
        with TemporaryDirectory() as tmp:
            image = Path(tmp) / "shot.png"
            image.write_bytes(_PNG)
            text = Path(tmp) / "notes.txt"
            text.write_text("hello", encoding="utf-8")

            class Case(unittest.TestCase):
                def test_case(self):
                    live_report.save_image(image, caption="首页")
                    live_report.attach(text, caption="响应")

            case, html = _run(Case, tmp)

        self.assertEqual(case["shots"], [{"caption": "首页", "bytes": len(_PNG), "mime": "image/png"}])
        self.assertEqual(
            case["attachments"],
            [{"name": "notes.txt", "caption": "响应", "bytes": 5, "mime": "text/plain"}],
        )
        self.assertIn("data:image/png;base64,", html)
        self.assertIn('download="notes.txt"', html)

    def test_missing_files_raise(self):
        class Case(unittest.TestCase):
            def test_case(self):
                with self.assertRaises(FileNotFoundError):
                    live_report.save_image("no-such-image.png")
                with self.assertRaises(FileNotFoundError):
                    live_report.attach("no-such-file.txt")

        with TemporaryDirectory() as tmp:
            case, _html = _run(Case, tmp)
        self.assertEqual(case["status"], "passed")
        self.assertEqual(case["shots"], [])
        self.assertEqual(case["attachments"], [])
