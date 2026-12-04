# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : __init__.py
# @Software: VSCode
# @Description: unittest-live-report 包入口与公开别名

"""unittest-live-report: 边跑边写的 unittest HTML 报告

测试用例里只需要 `from unittest_live_report import live_report`, 然后调 `live_report.log()`.
报告由 `LiveReport(suite).report(...)` 驱动, 用法与 BeautifulReport 接近.
分析已经生成的报告用 `read_report("report.html")`, 一次拿到运行清单、状态统计与全部用例记录.
"""

# ------------ this package ------------
from ._reader import read_report
from ._report import live_report
from ._result import LiveReport

__version__ = "0.1.0"

# 字母序, 只列公开名字
__all__ = [
    "LiveReport",
    "__version__",
    "live_report",
    "read_report",
]
