# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : test_result.py
# @Software: VSCode
# @Description: 结果映射测试: 通过 / 失败 / 异常 / 跳过 / xfail / xpass / 子测试 / 夹具错误

"""结果映射测试

一条原则: 报告里只出现 passed / failed / skipped 三种状态, 且一张卡片算一条.
"""

# ------------ standard library ------------
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# ------------ this package ------------
from tests import _suites
from unittest_live_report import LiveReport, read_report


def _run(suite, tmp, **options):
    """在临时目录里跑一套用例, 返回 (报告路径, 读回的数据)"""
    path = LiveReport(suite).report(description="tests", report_dir=tmp, **options)
    return path, read_report(path)


class TestStatusMapping(unittest.TestCase):
    """七种结局各自落成什么状态"""

    def test_statuses_and_counts(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.MixedResults)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)

        statuses = {case["name"]: case["status"] for case in data["cases"]}
        self.assertEqual(statuses["test_pass"], "passed")
        self.assertEqual(statuses["test_fail"], "failed")
        self.assertEqual(statuses["test_error"], "failed")
        self.assertEqual(statuses["test_skip"], "skipped")
        self.assertEqual(statuses["test_subtests_ok"], "passed")
        self.assertEqual(statuses["test_subtests_fail"], "failed")
        self.assertEqual(statuses["test_xfail"], "skipped")
        self.assertEqual(statuses["test_xpass"], "failed")
        self.assertEqual(
            data["counts"],
            {"total": 8, "passed": 2, "failed": 4, "skipped": 2},
        )

    def test_error_summary_and_traceback(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.MixedResults)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)
        cases = {case["name"]: case for case in data["cases"]}

        self.assertEqual(cases["test_error"]["error"], "RuntimeError: boom")
        self.assertIn("RuntimeError: boom", cases["test_error"]["traceback"])
        self.assertIn("AssertionError: 1 != 2", cases["test_fail"]["error"])
        self.assertIn("a != b", cases["test_fail"]["traceback"])

    def test_subtest_failure_keeps_labels(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.MixedResults)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)
        case = next(case for case in data["cases"] if case["name"] == "test_subtests_fail")
        self.assertIn("(sku='B')", case["error"])
        self.assertIn("AssertionError", case["error"])
        self.assertIn("B should be ok", case["traceback"])

    def test_string_assertion_summary_is_single_line(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.StringAssertionFail)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)

        case = data["cases"][0]
        self.assertTrue(case["error"].startswith("AssertionError: "))
        self.assertNotIn("\n", case["error"])
        self.assertIn("- expected", case["traceback"])

    def test_skip_and_xfail_reasons(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.MixedResults)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)
        cases = {case["name"]: case for case in data["cases"]}

        self.assertEqual(cases["test_skip"]["skip_reason"], "not ready")
        self.assertTrue(cases["test_xfail"]["skip_reason"].startswith("expected failure:"))
        self.assertIn("unexpected success", cases["test_xpass"]["error"])

    def test_json_record_shape(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.AllPassed)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)
        case = data["cases"][0]

        self.assertEqual(case["v"], 1)
        self.assertEqual(case["name"], "test_ok")
        self.assertEqual(case["desc"], "最简单的通过用例")
        self.assertTrue(case["nodeid"].endswith("::AllPassed::test_ok"))
        self.assertTrue(case["nodeid"].startswith("tests/"))
        self.assertTrue(case["started"])
        self.assertTrue(case["finished"])
        for key in ("logs", "shots", "attachments"):
            self.assertEqual(case[key], [])

    def test_manifest_and_runner_state(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.MixedResults)
        with TemporaryDirectory() as tmp:
            path, data = _run(suite, tmp)
            report = None
        self.assertTrue(Path(path).is_absolute())
        self.assertEqual(data["manifest"]["v"], 1)
        self.assertTrue(data["manifest"]["complete"])
        self.assertEqual(data["manifest"]["exitstatus"], 1)
        self.assertEqual(data["manifest"]["counts"], data["counts"])
        self.assertIn("python", data["manifest"]["env"])
        self.assertIn("platform", data["manifest"]["env"])

    def test_all_passed_exitstatus(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.AllPassed)
        with TemporaryDirectory() as tmp:
            report = LiveReport(suite)
            path = report.report(description="ok", report_dir=tmp)
            data = read_report(path)
        self.assertEqual(data["manifest"]["exitstatus"], 0)
        self.assertTrue(report.wasSuccessful())
        self.assertEqual(report.testsRun, 1)
        self.assertEqual(report.counts, {"total": 1, "passed": 1, "failed": 0, "skipped": 0})


class TestFixtureErrors(unittest.TestCase):
    """类夹具失败时没有 TestCase 对象, 仍要出一条卡, 否则统计会少一条"""

    def test_set_up_class_error(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.BrokenSetUpClass)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)

        self.assertEqual(data["counts"]["total"], 1)
        self.assertEqual(data["counts"]["failed"], 1)
        case = data["cases"][0]
        self.assertIn("setUpClass", case["nodeid"])
        self.assertEqual(case["error"], "RuntimeError: class fixture boom")
        self.assertIn("RuntimeError: class fixture boom", case["traceback"])

    def test_set_up_class_skip(self):
        suite = unittest.TestLoader().loadTestsFromTestCase(_suites.SkippedSetUpClass)
        with TemporaryDirectory() as tmp:
            _path, data = _run(suite, tmp)

        self.assertEqual(data["counts"], {"total": 1, "passed": 0, "failed": 0, "skipped": 1})
        case = data["cases"][0]
        self.assertIn("setUpClass", case["nodeid"])
        self.assertEqual(case["skip_reason"], "class fixture skipped")
