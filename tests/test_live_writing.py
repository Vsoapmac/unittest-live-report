# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : test_live_writing.py
# @Software: VSCode
# @Description: 实时落盘测试: 用例执行期间报告里就应该已经有前一条卡片

"""实时落盘测试

关键不是"跑完以后文件里有东西", 而是"跑到一半时文件里已经有东西":
页头先写, 每完成一条用例就追加一张卡片并 flush, 运行清单只在最后出现.
"""

# ------------ standard library ------------
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# ------------ this package ------------
from unittest_live_report import LiveReport


class TestLiveWriting(unittest.TestCase):
    """在用例内部读报告文件, 验证写盘时机"""

    def test_report_grows_during_run(self):
        state = {}
        seen = {}

        class Probe(unittest.TestCase):
            def test_first(self):
                pass

            def test_read_mid_run(self):
                html = Path(state["path"]).read_text(encoding="utf-8")
                seen["html"] = html
                self.assertIn("<!DOCTYPE html>", html)
                self.assertIn('<main id="rpt-cases">', html)
                self.assertIn('data-rpt-status="passed"', html)
                self.assertNotIn('id="rpt-run"', html)

        with TemporaryDirectory() as tmp:
            state["path"] = str(Path(tmp) / "live.html")
            suite = unittest.TestSuite([Probe("test_first"), Probe("test_read_mid_run")])
            path = LiveReport(suite).report(filename="live", report_dir=tmp)
            final = Path(path).read_text(encoding="utf-8")

        mid = seen["html"]
        # 读的时候只应有第一条用例的卡片
        self.assertEqual(mid.count('class="rpt-case-json"'), 1)
        self.assertIn("test_first", mid)
        self.assertNotIn("test_read_mid_run", mid)

        # 跑完以后才有页尾和运行清单
        self.assertIn('id="rpt-run"', final)
        self.assertIn("</html>", final)
        self.assertEqual(final.count('class="rpt-case-json"'), 2)

    def test_head_is_written_before_first_case(self):
        state = {}

        class Probe(unittest.TestCase):
            def test_head_only(self):
                html = Path(state["path"]).read_text(encoding="utf-8")
                state["html"] = html
                self.assertIn("<!DOCTYPE html>", html)
                self.assertNotIn('class="rpt-case-json"', html)

        with TemporaryDirectory() as tmp:
            state["path"] = str(Path(tmp) / "head.html")
            LiveReport(unittest.TestSuite([Probe("test_head_only")])).report(
                filename="head", report_dir=tmp
            )

        self.assertNotIn('class="rpt-case-json"', state["html"])
        self.assertIn('id="rpt-cases"', state["html"])
