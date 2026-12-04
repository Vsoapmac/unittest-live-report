# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : _store.py
# @Software: VSCode
# @Description: 报告系统的进程级状态, 供结果层与 live_report API 共用

"""存放报告用到的全部模块级状态

`live_report.log()` 这类公开接口拿不到 `LiveReport` 实例, 却必须知道当前在跑哪条用例,
所以这些状态只能放在模块级变量里.

这里存的是: 报告文件句柄, 当前用例, 运行开始时刻与状态计数.

嵌套运行 (在一个 LiveReport 驱动的用例里再起一个 LiveReport) 会互相覆盖这些变量,
目前不做处理.
"""

# ------------ standard library ------------
from datetime import datetime
from typing import Optional

# ------------ this package ------------
from ._case import CaseData
from ._writer import ReportFile

# ------------ constants ------------
# 本进程正在使用的报告文件; 报告没启用时是 None
_report_file: Optional[ReportFile] = None
# 当前正在跑的用例; 不在用例里时是 None
_current: Optional[CaseData] = None
# 本次运行的开始时刻, 收尾时写进运行清单
_started: Optional[datetime] = None
# 本次运行的计数: 状态名 -> 条数
_counts: dict = {}


# region ---------------------------- 报告文件 ----------------------------
def set_report_file(report_file: Optional[ReportFile]) -> None:
    """记下本次运行的报告文件, 传 None 表示报告被关掉"""
    global _report_file
    _report_file = report_file


def get_report_file() -> Optional[ReportFile]:
    """取本进程正在使用的报告文件, 报告没启用时返回 None"""
    return _report_file
# endregion ---------------------------- 报告文件 ----------------------------


# region ---------------------------- 当前用例 ----------------------------
def set_current(case: Optional[CaseData]) -> None:
    """把一条用例设为当前用例, 公开接口写的内容都归它; 传 None 表示用例已结束"""
    global _current
    _current = case


def get_current() -> Optional[CaseData]:
    """取当前正在跑的用例, 不在用例里时返回 None"""
    return _current
# endregion ---------------------------- 当前用例 ----------------------------


# region ---------------------------- 运行时刻 ----------------------------
def set_started(moment: datetime) -> None:
    """记下运行开始时刻"""
    global _started
    _started = moment


def get_started() -> datetime:
    """取运行开始时刻, 还没有值时退回当前时刻"""
    return _started if _started is not None else datetime.now().astimezone()
# endregion ---------------------------- 运行时刻 ----------------------------


# region ---------------------------- 计数 ----------------------------
def count(status: str) -> None:
    """给某个状态的计数加一, 状态只会是 passed / failed / skipped 之一"""
    _counts[status] = _counts.get(status, 0) + 1


def get_counts() -> dict:
    """取运行结束时写进运行清单的计数

    Returns:
        dict: total / passed / failed / skipped 四项, 缺的补 0
    """
    return {
        "total": sum(_counts.values()),
        "passed": _counts.get("passed", 0),
        "failed": _counts.get("failed", 0),
        "skipped": _counts.get("skipped", 0),
    }
# endregion ---------------------------- 计数 ----------------------------


# region ---------------------------- 生命周期 ----------------------------
def reset() -> None:
    """运行开始时清空全部状态, 免得上一次运行的数据留到这一次

    新增状态时必须同步加进这个函数, 否则会跨运行残留.
    """
    global _report_file, _current, _started, _counts
    _report_file = None
    _current = None
    _started = None
    _counts = {}
# endregion ---------------------------- 生命周期 ----------------------------
