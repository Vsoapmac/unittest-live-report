# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : _result.py
# @Software: VSCode
# @Description: unittest 结果收集器兼运行驱动器, 边跑边把每条用例写进报告

"""把一套 unittest.TestSuite 跑成一份边跑边写的 HTML 报告

`LiveReport` 同时是 `unittest.TestResult` 和这次运行的驱动器:

    - `report()` 打开报告文件, 调 `suite.run(self)`, 最后补页尾与运行清单;
    - `startTest` / `stopTest` 负责一条用例的开始与收尾;
    - `add*` 系列回调负责把 unittest 的结果翻译成 passed / failed / skipped.

`report()` 只驱动一次; 想再跑一遍请新建一个 `LiveReport`.
"""

# ------------ standard library ------------
import inspect
import platform
import sys
import time
import traceback as _traceback
import unittest
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

# ------------ this package ------------
from . import _store
from ._case import (
    STATUS_FAILED,
    STATUS_PASSED,
    STATUS_SKIPPED,
    CaseData,
)
from ._render import page_head, page_tail
from ._render.case import render_case
from ._writer import ReportFile

# ------------ constants ------------
# 没传 description 时用的报告标题
DEFAULT_REPORT_TITLE = "unittest report"
# 没传 filename 时用的文件名
DEFAULT_REPORT_FILENAME = "report.html"
# 进程被中断时写进运行清单的退出码, 与 pytest 的约定保持一致
EXIT_INTERRUPTED = 2


# region ---------------------------- 小工具 ----------------------------
def _now() -> datetime:
    """取当前时刻, 带本地时区"""
    return datetime.now().astimezone()


def _nodeid(test: unittest.TestCase) -> str:
    """拼出 `文件::类::方法` 形式的用例标识, 路径相对当前工作目录

    Args:
        test (unittest.TestCase): 用例对象

    Returns:
        str: 形如 `tests/test_a.py::TestLogin::test_ok` 的标识; 用例定义在
            site-packages 等目录之外时退回绝对路径
    """
    cls = type(test)
    module = sys.modules.get(cls.__module__)
    raw = getattr(module, "__file__", "") or ""
    if raw:
        source = Path(raw).resolve()
        try:
            label = source.relative_to(Path.cwd().resolve()).as_posix()
        except ValueError:
            label = source.as_posix()
    else:
        label = cls.__module__
    method = getattr(test, "_testMethodName", "") or ""
    parts = [label, cls.__qualname__]
    if method:
        parts.append(method)
    return "::".join(parts)


def _name(test: unittest.TestCase) -> str:
    """取卡片标题: 优先测试方法名, 取不到时退回用例 id"""
    return getattr(test, "_testMethodName", "") or test.id()


def _doc(test: unittest.TestCase) -> str:
    """取测试方法的 docstring, 作为卡片描述

    Args:
        test (unittest.TestCase): 用例对象

    Returns:
        str: 清掉多余缩进的 docstring 正文; 没有 docstring 时是空串
    """
    method_name = getattr(test, "_testMethodName", "") or ""
    method = getattr(test, method_name, None)
    # 必须走 cleandoc: docstring 原文带缩进, 直接渲染会是一层层阶梯
    return inspect.cleandoc(getattr(method, "__doc__", "") or "")


def _error_line(err: tuple) -> str:
    """把 exc_info 整理成一行错误摘要

    Args:
        err (tuple): `sys.exc_info()` 的三元组

    Returns:
        str: 形如 `AssertionError: 500 != 200`; 没有消息时只有异常类型名
    """
    exc_type, exc = err[0], err[1]
    text = str(exc).strip()
    # 字符串断言的异常消息自带多行 diff, 摘要只取第一行
    first = text.splitlines()[0].strip() if text else ""
    return f"{exc_type.__name__}: {first}" if first else exc_type.__name__


def _traceback_text(err: tuple) -> str:
    """把 exc_info 排成完整 traceback 文本"""
    return "".join(_traceback.format_exception(*err))


def _subtest_label(subtest: object) -> str:
    """取子测试的描述文字, 例如 `[sku=A100]`, 用作错误摘要的前缀"""
    describe = getattr(subtest, "_subDescription", None)
    if callable(describe):
        try:
            return str(describe())
        except Exception:  # 描述取不出来不该影响报告
            return str(subtest)
    return str(subtest)
# endregion ---------------------------- 小工具 ----------------------------


# region ---------------------------- 驱动器 ----------------------------
class LiveReport(unittest.TestResult):
    """边跑边写的 unittest 报告

    用法::

        suite = unittest.TestLoader().loadTestsFromTestCase(TestDemo)
        path = LiveReport(suite).report(
            filename="report",
            description="回归测试",
            report_dir="reports",
        )

    运行期间每完成一条用例就写一张卡片并 flush, 浏览器刷新即可看到; 进程被 IDE
    强杀时已完成的卡片仍然留在磁盘上, 只是没有页尾与运行清单.

    Args:
        suite (unittest.TestSuite): 要执行的用例集合
    """

    def __init__(self, suite: unittest.TestSuite) -> None:
        super().__init__()
        # 要执行的套件, report() 里原样 run
        self.suite = suite
        # 一个实例只驱动一次: TestResult 的 failures / testsRun 会累加, 复用会串数据
        self._ran = False
        # 这次运行是不是被 Ctrl+C 打断的, 决定运行清单里的 exitstatus
        self._interrupted = False
        # 当前用例的开始时刻 (time.perf_counter)
        self._started_at = 0.0
        # 当前用例是否收到过任何一个 add* 回调; 没收到说明它被打断了, 不该出卡
        self._completed = False
        self._failed = False
        self._skipped = False
        self._skip_reason = ""
        # 当前用例的失败现场 (子测试标签或空串, traceback 文本, 一行摘要)
        self._errors: List[Tuple[str, str, str]] = []

    @property
    def counts(self) -> dict:
        """本次运行的计数, 与报告页脚、运行清单里的数字一致

        Returns:
            dict: total / passed / failed / skipped 四项
        """
        return _store.get_counts()

    # region ---------------------------- 驱动 ----------------------------
    def report(
        self,
        description: Optional[str] = None,
        filename: Optional[str] = None,
        report_dir: Optional[str] = None,
        log_path: Optional[str] = None,
    ) -> Optional[Path]:
        """跑套件并生成报告, 返回报告文件的绝对路径

        报告在第一条用例执行前就已创建, 每完成一条用例追加一张卡片. 报告路径不可写
        时只打一行告警, 套件照常跑完, 此时返回 None.

        Args:
            description (Optional[str]): 报告标题, 同时用作页面标题和一级标题
            filename (Optional[str]): 报告文件名, 没有 `.html` 后缀会自动补上
            report_dir (Optional[str]): 报告目录, 不存在会自动创建
            log_path (Optional[str]): `report_dir` 的旧叫法, 两者等价;
                同时给出时以 `report_dir` 为准

        Returns:
            Optional[Path]: 报告文件的绝对路径; 报告打不开时是 None

        Raises:
            RuntimeError: 同一个实例第二次调用 `report()`

        Example:
            >>> suite = unittest.TestLoader().loadTestsFromTestCase(TestDemo)
            >>> path = LiveReport(suite).report(filename="report")  # doctest: +SKIP
        """
        if self._ran:
            raise RuntimeError(
                "unittest-live-report: this LiveReport has already run; "
                "create a new LiveReport(suite) for another run."
            )
        self._ran = True

        path = self._resolve_path(filename, report_dir, log_path)
        _store.reset()
        _store.set_started(_now())
        opened = self._open(path, description)
        try:
            self.startTestRun()
            try:
                self.suite.run(self)
            finally:
                self.stopTestRun()
        except KeyboardInterrupt:
            # 中断的用例在 stopTest 里已经丢弃; 这里记下状态, 让页尾写 exitstatus=2
            self._interrupted = True
            raise
        finally:
            # 无论是正常跑完、用例抛错还是 Ctrl+C, 都尽量把页尾补上
            self._close(path)
        return path if opened else None

    def _resolve_path(
        self,
        filename: Optional[str],
        report_dir: Optional[str],
        log_path: Optional[str],
    ) -> Path:
        """把三个路径参数拼成报告文件的绝对路径

        Args:
            filename (Optional[str]): 文件名, 缺省是 `report.html`
            report_dir (Optional[str]): 报告目录, 缺省是当前工作目录
            log_path (Optional[str]): `report_dir` 的旧叫法

        Returns:
            Path: 报告文件的绝对路径
        """
        base = report_dir if report_dir is not None else log_path
        target_dir = Path(base) if base else Path.cwd()
        name = Path(filename) if filename else Path(DEFAULT_REPORT_FILENAME)
        if name.suffix.lower() != ".html":
            name = name.with_name(name.name + ".html")
        return (target_dir / name).resolve()

    def _open(self, path: Path, description: Optional[str]) -> bool:
        """创建报告文件并写入页头

        Args:
            path (Path): 报告文件路径
            description (Optional[str]): 报告标题

        Returns:
            bool: 文件是否已经准备好; False 表示只告警、不写报告
        """
        report_file = ReportFile(path)
        try:
            report_file.open()
            report_file.write(
                page_head(description or DEFAULT_REPORT_TITLE, _meta_line())
            )
        except (OSError, RuntimeError) as exc:
            # 报告自己的问题绝不能弄挂用户的测试: 告警后照常把套件跑完
            _warn(f"unittest-live-report: cannot write the report ({exc})")
            report_file.close()
            return False
        _store.set_report_file(report_file)
        _note(f"[live-report] report will be written to {path}")
        return True

    def _close(self, path: Path) -> None:
        """补上页尾与运行清单, 然后关闭报告文件

        Args:
            path (Path): 报告文件路径, 只用于终端提示
        """
        report_file = _store.get_report_file()
        if report_file is None:
            return
        try:
            report_file.finish(page_tail(self._run_info()))
        except (OSError, RuntimeError) as exc:
            _warn(f"unittest-live-report: cannot finish the report ({exc})")
            report_file.close()
            _store.set_report_file(None)
            return
        _store.set_report_file(None)
        _note(f"[live-report] report finished: {path}")

    def _run_info(self) -> dict:
        """组装写进页尾的运行清单

        Returns:
            dict: 退出码, 计数, 起止时间与环境信息. `exitstatus` 是本包合成的:
                0 = 全部通过, 1 = 有失败或异常, 2 = 被 Ctrl+C 打断
        """
        counts = _store.get_counts()
        if self._interrupted:
            exitstatus = EXIT_INTERRUPTED
        elif counts["failed"]:
            exitstatus = 1
        else:
            exitstatus = 0
        started = _store.get_started()
        return {
            "exitstatus": exitstatus,
            "counts": counts,
            "started": started.isoformat(),
            "ended": _now().isoformat(),
            "env": {
                "python": platform.python_version(),
                "platform": platform.system().lower(),
                "cwd": str(Path.cwd()),
            },
        }
    # endregion ---------------------------- 驱动 ----------------------------

    # region ---------------------------- 结果回调 ----------------------------
    def startTest(self, test: unittest.TestCase) -> None:
        """用例开始: 建一条空的用例数据, 让 `live_report.*` 有地方落内容"""
        super().startTest(test)
        self._completed = False
        self._failed = False
        self._skipped = False
        self._skip_reason = ""
        self._errors = []
        self._started_at = time.perf_counter()
        if isinstance(test, unittest.TestCase):
            _store.set_current(
                CaseData(
                    nodeid=_nodeid(test),
                    name=_name(test),
                    desc=_doc(test),
                    started=_now(),
                )
            )
        else:
            _store.set_current(None)

    def stopTest(self, test: unittest.TestCase) -> None:
        """用例结束: 补上状态与耗时, 写出一张卡片

        没收到任何 `add*` 回调的用例说明执行被打断了 (例如 Ctrl+C), 直接丢弃,
        免得把一条没跑完的用例写成 passed.
        """
        super().stopTest(test)
        case = _store.get_current()
        _store.set_current(None)
        if case is None or not self._completed:
            return
        if self._failed:
            case.status = STATUS_FAILED
            case.error = self._summary()
            case.traceback = "\n".join(text for _label, text, _line in self._errors)
        elif self._skipped:
            case.status = STATUS_SKIPPED
            case.skip_reason = self._skip_reason
        else:
            case.status = STATUS_PASSED
        case.finished = _now()
        case.duration = round(time.perf_counter() - self._started_at, 2)
        self._write_card(case)

    def addSuccess(self, test: unittest.TestCase) -> None:
        """用例通过"""
        super().addSuccess(test)
        self._completed = True

    def addFailure(self, test: unittest.TestCase, err: tuple) -> None:
        """断言失败"""
        super().addFailure(test, err)
        self._completed = True
        self._failed = True
        self._errors.append(("", _traceback_text(err), _error_line(err)))

    def addError(self, test: object, err: tuple) -> None:
        """异常; 没有用例对象的 (类 / 模块夹具失败) 当场单独出一张失败卡"""
        super().addError(test, err)
        if _store.get_current() is None:
            self._write_holder(
                test,
                STATUS_FAILED,
                error=_error_line(err),
                traceback=_traceback_text(err),
            )
            return
        self._completed = True
        self._failed = True
        self._errors.append(("", _traceback_text(err), _error_line(err)))

    def addSkip(self, test: object, reason: str) -> None:
        """跳过; 类 / 模块夹具抛 SkipTest 时也没有用例对象, 单独出一张跳过卡"""
        super().addSkip(test, reason)
        if _store.get_current() is None:
            self._write_holder(test, STATUS_SKIPPED, skip_reason=str(reason))
            return
        self._completed = True
        self._skipped = True
        self._skip_reason = str(reason)

    def addExpectedFailure(self, test: unittest.TestCase, err: tuple) -> None:
        """预期失败: 与 pytest 版的 xfail 一致, 归到 skipped"""
        super().addExpectedFailure(test, err)
        self._completed = True
        self._skipped = True
        self._skip_reason = f"expected failure: {_error_line(err)}"

    def addUnexpectedSuccess(self, test: unittest.TestCase) -> None:
        """预期失败却通过了: 与 pytest 版的 xpass 一致, 归到 failed"""
        super().addUnexpectedSuccess(test)
        self._completed = True
        self._failed = True
        message = "unexpected success: the test was expected to fail but passed"
        self._errors.append(("", message, message))

    def addSubTest(
        self,
        test: unittest.TestCase,
        subtest: object,
        err: Optional[tuple],
    ) -> None:
        """子测试结束; 失败时把子测试标签一起记进错误摘要"""
        super().addSubTest(test, subtest, err)
        self._completed = True
        if err is None:
            return
        self._failed = True
        self._errors.append(
            (_subtest_label(subtest), _traceback_text(err), _error_line(err))
        )
    # endregion ---------------------------- 结果回调 ----------------------------

    # region ---------------------------- 落盘 ----------------------------
    def _summary(self) -> str:
        """取第一处失败的一行摘要, 子测试失败时带上它的标签"""
        if not self._errors:
            return ""
        label, _text, line = self._errors[0]
        if label and line:
            return f"{label} {line}"
        return line or label

    def _write_card(self, case: CaseData) -> None:
        """把一张卡片写进报告并计数; 写不进去就关掉报告, 测试继续跑"""
        report_file = _store.get_report_file()
        if report_file is None:
            return
        try:
            report_file.write(render_case(case))
        except (OSError, RuntimeError) as exc:
            _warn(
                f"unittest-live-report: cannot write a case card ({exc}); "
                "reporting is disabled for the rest of this run"
            )
            report_file.close()
            _store.set_report_file(None)
            return
        _store.count(case.status)

    def _write_holder(
        self,
        test: object,
        status: str,
        *,
        error: str = "",
        traceback: str = "",
        skip_reason: str = "",
    ) -> None:
        """给没有 TestCase 对象的夹具错误单独写一张卡片

        Args:
            test (object): unittest 传进来的 `_ErrorHolder`
            status (str): passed / failed / skipped
            error (str): 一行错误摘要
            traceback (str): 完整 traceback
            skip_reason (str): 跳过原因
        """
        label = getattr(test, "description", None) or str(test)
        moment = _now()
        self._write_card(
            CaseData(
                nodeid=label,
                name=label,
                status=status,
                started=moment,
                finished=moment,
                error=error,
                traceback=traceback,
                skip_reason=skip_reason,
            )
        )
    # endregion ---------------------------- 落盘 ----------------------------


def _meta_line() -> str:
    """拼出页头里那行环境信息"""
    return f"unittest · python={platform.python_version()} · {platform.system().lower()}"


def _note(message: str) -> None:
    """把一行普通提示写到终端标准错误"""
    print(message, file=sys.stderr)


def _warn(message: str) -> None:
    """把报告自身的告警写到终端标准错误, 绝不让它中断测试"""
    print(message, file=sys.stderr)
# endregion ---------------------------- 驱动器 ----------------------------
