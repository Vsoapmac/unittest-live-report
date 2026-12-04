# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : test_reader.py
# @Software: VSCode
# @Description: read_report 解析测试: 完整 / 截断 / 坏 JSON / 非本包报告

"""read_report 解析测试

重点在"截断报告"这一档: 进程被 IDE 强杀时没有运行清单, 但已经写出的卡片仍要能
读出来, 且 counts 只按卡片现算.
"""

# ------------ standard library ------------
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# ------------ this package ------------
from tests import _suites
from unittest_live_report import LiveReport, read_report

# 与写出端一一对应; 只在本测试里用来人为制造截断与损坏
_CASE_BLOCK = re.compile(
    r'<script type="application/json" class="rpt-case-json">.*?</script>', re.S
)
_RUN_BLOCK = re.compile(
    r'<script type="application/json" id="rpt-run">.*?</script>', re.S
)


def _make(tmp, name="report", case_class=_suites.AllPassed):
    """跑一份报告, 返回报告路径"""
    suite = unittest.TestLoader().loadTestsFromTestCase(case_class)
    return LiveReport(suite).report(filename=name, report_dir=tmp)


class TestReadReport(unittest.TestCase):
    """完整报告的读取"""

    def test_complete_report(self):
        with TemporaryDirectory() as tmp:
            path = _make(tmp, case_class=_suites.MixedResults)
            data = read_report(path)

        self.assertIsNotNone(data["manifest"])
        self.assertTrue(data["manifest"]["complete"])
        self.assertEqual(data["counts"]["total"], len(data["cases"]))
        self.assertEqual(data["counts"]["total"], 8)
        self.assertEqual(set(data["cases"][0]), {
            "v", "nodeid", "name", "desc", "status", "duration", "started",
            "finished", "error", "traceback", "skip_reason", "logs", "shots",
            "attachments",
        })


class TestTruncatedReport(unittest.TestCase):
    """没有运行清单的报告"""

    def test_truncated_manifest_is_none(self):
        with TemporaryDirectory() as tmp:
            path = Path(_make(tmp))
            html = path.read_text(encoding="utf-8")
            path.write_text(_RUN_BLOCK.sub("", html), encoding="utf-8")
            data = read_report(path)

        self.assertIsNone(data["manifest"])
        self.assertEqual(data["counts"], {"total": 1, "passed": 1, "failed": 0, "skipped": 0})
        self.assertEqual(len(data["cases"]), 1)


class TestBrokenReport(unittest.TestCase):
    """坏输入的错误类型"""

    def test_broken_json_raises_value_error(self):
        with TemporaryDirectory() as tmp:
            path = Path(_make(tmp))
            html = path.read_text(encoding="utf-8")
            path.write_text(
                _CASE_BLOCK.sub(
                    '<script type="application/json" class="rpt-case-json">{oops</script>',
                    html,
                    count=1,
                ),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_report(path)

    def test_not_a_report_raises_value_error(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "plain.html"
            path.write_text("<html><body>hi</body></html>", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_report(path)

    def test_missing_file_raises(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                read_report(Path(tmp) / "nope.html")
