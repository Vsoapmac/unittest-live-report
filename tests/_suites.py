# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : _suites.py
# @Software: VSCode
# @Description: 测试用的套件素材, 故意做成各种结果供各测试文件复用

"""测试用的用例集合

模块名不以 `test_` 开头, `unittest discover` 不会直接收集这里; 测试文件按需挑类
装进套件, 这样各种失败场景就不会污染仓库自己的测试运行.
"""

# ------------ standard library ------------
import unittest


class AllPassed(unittest.TestCase):
    """全部通过"""

    def test_ok(self):
        """最简单的通过用例"""
        self.assertEqual(1 + 1, 2)


class MixedResults(unittest.TestCase):
    """覆盖通过 / 失败 / 异常 / 跳过 / 预期失败 / 意外通过 / 子测试"""

    def test_pass(self):
        """通过"""
        self.assertTrue(True)

    def test_fail(self):
        """断言失败"""
        self.assertEqual(1, 2, "a != b")

    def test_error(self):
        """抛异常"""
        raise RuntimeError("boom")

    @unittest.skip("not ready")
    def test_skip(self):
        """被跳过"""
        pass

    @unittest.expectedFailure
    def test_xfail(self):
        """预期失败, 实际失败"""
        self.assertEqual(1, 2)

    @unittest.expectedFailure
    def test_xpass(self):
        """预期失败, 实际通过"""
        pass

    def test_subtests_ok(self):
        """子测试全过"""
        for sku in ("A", "B"):
            with self.subTest(sku=sku):
                self.assertTrue(sku)

    def test_subtests_fail(self):
        """子测试里有失败"""
        for sku, ok in (("A", True), ("B", False)):
            with self.subTest(sku=sku):
                self.assertTrue(ok, f"{sku} should be ok")


class StringAssertionFail(unittest.TestCase):
    """字符串比较失败: 异常消息自带多行 diff, 摘要必须只取第一行"""

    def test_strings(self):
        self.assertEqual("expected", "actual", "msg")


class BrokenSetUpClass(unittest.TestCase):
    """类夹具直接抛异常: 没有 TestCase 对象, 只能单独出一张卡"""

    @classmethod
    def setUpClass(cls):
        raise RuntimeError("class fixture boom")

    def test_never_runs(self):
        pass


class SkippedSetUpClass(unittest.TestCase):
    """类夹具抛 SkipTest"""

    @classmethod
    def setUpClass(cls):
        raise unittest.SkipTest("class fixture skipped")

    def test_never_runs(self):
        pass


class InterruptingCase(unittest.TestCase):
    """按显式顺序装进套件, 用来模拟 Ctrl+C"""

    def test_before(self):
        """中断之前完成的用例"""
        pass

    def test_interrupt(self):
        """执行到这里时抛 KeyboardInterrupt"""
        raise KeyboardInterrupt

    def test_after(self):
        """中断之后不会再跑"""
        pass
