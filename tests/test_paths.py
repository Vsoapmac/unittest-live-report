# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : test_paths.py
# @Software: VSCode
# @Description: 报告路径与失败隔离测试

"""报告路径与失败隔离测试

约定:
    - filename 没有 .html 后缀时自动补上, 返回值永远是绝对路径;
    - report_dir 与 log_path 等价, 同时给出时以 report_dir 为准;
    - 报告写不进去只告警, 套件照常跑完, report() 返回 None;
    - 一个实例只能驱动一次.
"""

# ------------ standard library ------------
import io
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

# ------------ this package ------------
from unittest_live_report import LiveReport, read_report


class TestReportPaths(unittest.TestCase):
    """路径解析与返回值"""

    def test_filename_suffix_and_absolute_path(self):
        with TemporaryDirectory() as tmp:
            path = LiveReport(unittest.TestSuite()).report(filename="demo", report_dir=tmp)
            self.assertTrue(path.is_absolute())
            self.assertEqual(path.name, "demo.html")
            self.assertTrue(path.is_file())

    def test_default_filename(self):
        with TemporaryDirectory() as tmp:
            path = LiveReport(unittest.TestSuite()).report(report_dir=tmp)
        self.assertEqual(path.name, "report.html")

    def test_report_dir_is_created(self):
        with TemporaryDirectory() as tmp:
            nested = Path(tmp) / "a" / "b"
            path = LiveReport(unittest.TestSuite()).report(report_dir=str(nested))
            self.assertTrue(path.is_file())
            self.assertEqual(path.parent, nested.resolve())

    def test_log_path_alias(self):
        with TemporaryDirectory() as tmp:
            path = LiveReport(unittest.TestSuite()).report(filename="old", log_path=tmp)
        self.assertEqual(path.parent, Path(tmp).resolve())

    def test_report_dir_wins_over_log_path(self):
        with TemporaryDirectory() as tmp:
            first = Path(tmp) / "one"
            second = Path(tmp) / "two"
            path = LiveReport(unittest.TestSuite()).report(
                filename="x", report_dir=str(first), log_path=str(second)
            )
            self.assertEqual(path.parent, first.resolve())

    def test_empty_suite_still_writes_report(self):
        with TemporaryDirectory() as tmp:
            path = LiveReport(unittest.TestSuite()).report(report_dir=tmp)
            data = read_report(path)
        self.assertEqual(data["counts"], {"total": 0, "passed": 0, "failed": 0, "skipped": 0})
        self.assertEqual(data["manifest"]["exitstatus"], 0)
        self.assertTrue(data["manifest"]["complete"])


class TestReportFailure(unittest.TestCase):
    """报告自己的问题不能弄挂用户的测试"""

    def test_unwritable_path_still_runs_suite(self):
        with TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not-a-dir"
            blocker.write_text("x", encoding="utf-8")
            ran = []

            class Case(unittest.TestCase):
                def test_ok(self):
                    ran.append(True)

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                result = LiveReport(unittest.TestSuite([Case("test_ok")])).report(
                    report_dir=str(blocker)
                )

        self.assertIsNone(result)
        self.assertEqual(ran, [True])
        self.assertIn("cannot write the report", stderr.getvalue())

    def test_second_report_call_raises(self):
        with TemporaryDirectory() as tmp:
            report = LiveReport(unittest.TestSuite())
            report.report(filename="first", report_dir=tmp)
            with self.assertRaises(RuntimeError):
                report.report(filename="second", report_dir=tmp)
