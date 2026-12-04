# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : test_interrupt.py
# @Software: VSCode
# @Description: 中断测试: IDE 强杀与 Ctrl+C 两条路径

"""中断测试

两条路径要分开验证:

    1. 硬杀 (VSCode / PyCharm 的停止按钮, Windows 上是 TerminateProcess):
       任何 Python 代码都不会再执行, 靠的是每张卡片写完就 flush;
    2. Ctrl+C: 进程能捕获 KeyboardInterrupt, 除了保留已完成卡片, 还会补页尾与
       运行清单 (exitstatus=2), 并丢弃执行到一半的那条用例.
"""

# ------------ standard library ------------
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# ------------ this package ------------
from tests import _suites
from unittest_live_report import LiveReport, read_report

# 子进程脚本: 跑完两条用例后在第三条里硬退出, 等价于 IDE 点停止
_CHILD = """
import os
import sys
import unittest

from unittest_live_report import LiveReport


class Child(unittest.TestCase):
    def test_a(self):
        pass

    def test_b(self):
        pass

    def test_kill(self):
        os._exit(9)


suite = unittest.TestSuite([Child("test_a"), Child("test_b"), Child("test_kill")])
LiveReport(suite).report(filename="killed", report_dir=sys.argv[1], description="killed")
"""


class TestHardKill(unittest.TestCase):
    """进程被强杀"""

    def test_finished_cards_survive(self):
        with TemporaryDirectory() as tmp:
            script = Path(tmp) / "child.py"
            script.write_text(textwrap.dedent(_CHILD), encoding="utf-8")
            process = subprocess.run(
                [sys.executable, str(script), tmp],
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(process.returncode, 9, process.stderr)

            data = read_report(Path(tmp) / "killed.html")

        self.assertIsNone(data["manifest"])
        self.assertEqual([case["name"] for case in data["cases"]], ["test_a", "test_b"])
        self.assertEqual(data["counts"], {"total": 2, "passed": 2, "failed": 0, "skipped": 0})


class TestKeyboardInterrupt(unittest.TestCase):
    """Ctrl+C"""

    def test_partial_case_is_dropped_and_manifest_written(self):
        suite = unittest.TestSuite(
            [
                _suites.InterruptingCase("test_before"),
                _suites.InterruptingCase("test_interrupt"),
                _suites.InterruptingCase("test_after"),
            ]
        )
        with TemporaryDirectory() as tmp:
            with self.assertRaises(KeyboardInterrupt):
                LiveReport(suite).report(filename="ctrl", report_dir=tmp)
            data = read_report(Path(tmp) / "ctrl.html")

        # 执行到一半的用例不出卡, 之后的那条也没跑
        self.assertEqual([case["name"] for case in data["cases"]], ["test_before"])
        self.assertTrue(data["manifest"]["complete"])
        self.assertEqual(data["manifest"]["exitstatus"], 2)
        self.assertEqual(data["manifest"]["counts"]["total"], 1)
