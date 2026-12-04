# -*- coding: utf-8 -*-
# @Time    : 2026-12-04
# @Author  : Vsoapmac
# @File    : _case.py
# @Software: VSCode
# @Description: 一条用例的数据模型, 不碰 HTML

"""存放一条用例的展示数据

卡片长什么样归 `_render.case`, 这个模块既不知道 HTML 也不知道 CSS 类名, 所以结果层
与渲染层都可以放心依赖它.
"""

# ------------ standard library ------------
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

# ------------ constants ------------
# 用例的三种状态, 也是页面筛选按钮的三个取值
STATUS_PASSED = "passed"
STATUS_FAILED = "failed"
STATUS_SKIPPED = "skipped"


# region ---------------------------- 用例数据 ----------------------------
@dataclass
class CaseData:
    """一条用例的全部展示信息

    用例开始时先建好骨架 (nodeid / name / desc / started), 执行期间由 `live_report.*`
    往里追加日志, 收尾时结果层再补上状态, 耗时与错误信息.
    """

    # 用例标识, 形如 tests/test_a.py::TestLogin::test_ok
    nodeid: str = ""
    # 用例方法名, 作为卡片主标题
    name: str = ""
    # 用例方法的 docstring, 显示在卡片详情区的顶部; 没有就是空串
    desc: str = ""
    # passed / failed / skipped 之一
    status: str = STATUS_PASSED
    # 开始与结束时刻 (带本地时区); 取不到时是 None, 卡片上对应位置留空
    started: Optional[datetime] = None
    finished: Optional[datetime] = None
    # 用例本身的耗时, 单位是秒, 已保留两位小数
    duration: float = 0.0
    # 跳过原因, 只有跳过用例非空
    skip_reason: str = ""
    # 错误摘要, 例如 "AssertionError: 500 != 200"; 通过用例是空串
    error: str = ""
    # 完整 traceback 原文; 通过用例是空串
    traceback: str = ""
    # 用例执行期间写下的日志行, 按调用顺序; 每项是
    # (时间戳, 原始文本, 已转义的 HTML 片段, 是否带样式)
    logs: List[tuple] = field(default_factory=list)
    # 用例执行期间保存的截图, 按调用顺序; 每项是
    # (data URI, 图注或空串, 图片字节数, MIME 类型)
    shots: List[tuple] = field(default_factory=list)
    # 用例执行期间添加的附件, 按调用顺序; 每项是
    # (data URI, 文件名, 说明或空串, 字节数, MIME 类型)
    attachments: List[tuple] = field(default_factory=list)

    def json_record(self) -> dict:
        """取这条用例的 JSON 记录

        `v` 是记录格式版本号: 加字段不动它, 改字段名或改字段含义才递增. 脚本读可选
        字段时键缺失按空处理, 新旧报告都能读. 字段与 pytest-live-report 的同名记录
        对齐, 两份报告可以用同一套脚本分析.

        Returns:
            dict: 含 nodeid / name / status / duration / 起止时间 / 错误与跳过原因,
                以及日志, 截图与附件的摘要; 附件数据不在里面

        Example:
            >>> CaseData(nodeid="tests/t.py::T::test_x", status="passed").json_record()["status"]
            'passed'
        """
        return {
            "v": 1,
            "nodeid": self.nodeid,
            "name": self.name,
            "desc": self.desc,
            "status": self.status,
            "duration": self.duration,
            "started": "" if self.started is None else self.started.isoformat(),
            "finished": "" if self.finished is None else self.finished.isoformat(),
            "error": self.error,
            "traceback": self.traceback,
            "skip_reason": self.skip_reason,
            # 普通文本的 html 与 text 完全相同, 不必再存一份
            "logs": [
                {"ts": stamp, "text": text, "html": html}
                if styled
                else {"ts": stamp, "text": text}
                for stamp, text, html, styled in self.logs
            ],
            # 只给摘要: 脚本靠这几项就能核对截图存进来了没有
            "shots": [
                {"caption": note, "bytes": size, "mime": mime}
                for _uri, note, size, mime in self.shots
            ],
            # 附件同理: 名字 / 说明 / 大小 / 类型够核对, 原件在卡片的下载链接里
            "attachments": [
                {"name": name, "caption": note, "bytes": size, "mime": mime}
                for _uri, name, note, size, mime in self.attachments
            ],
        }
# endregion ---------------------------- 用例数据 ----------------------------
