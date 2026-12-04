# AGENTS.md

给在这个仓库里工作的 AI 编码代理看；人类贡献者也可以参考。

## 项目是什么

`unittest-live-report` 是 `unittest` 的实时 HTML 报告库：`LiveReport(suite).report(...)`
驱动套件，每跑完一条用例就往单个自包含 HTML 文件里追加一张卡片。

- 运行时**零第三方依赖**，只用标准库 + 包内静态资源。
- 支持 Python 3.10+，面向 PyPI 发布。
- 与同作者的 `pytest-live-report` 共用页面结构和用例 JSON 契约（`v=1`）。

## 常用命令

```console
$ uv sync                                              # 建/更新 .venv 并装成本包
$ .venv\Scripts\python -m unittest discover -s tests -t . -v   # 32 条测试
$ uv build                                             # dist/ 下的 wheel + sdist
```

- Windows 用 `.venv\Scripts\python`，POSIX 用 `.venv/bin/python`。
- 仓库的 `.venv` 里**没有 pytest**（运行时零依赖，测试也只用 unittest），不要写
  pytest 风格的测试或 fixture。
- 提交前不要留下 `__pycache__`、`output/`、`dist/`（都已在 `.gitignore` 里）。

## 目录结构

```text
src/unittest_live_report/
├── __init__.py      公开导出：LiveReport / live_report / read_report / __version__
├── _result.py       LiveReport：驱动套件、结果回调、中断处理、落盘
├── _report.py       live_report 的六个 API 与图片/附件内联
├── _case.py         CaseData 与每条用例的 JSON 记录（v=1）
├── _reader.py       read_report()：解析 rpt-run 与 rpt-case-json
├── _store.py        进程级状态：当前用例、报告文件、计数、开始时刻
├── _writer.py       报告文件句柄，每次写入都 flush
├── _render/         HTML 卡片、页头页尾、CSS、JS、模板
│   └── static/      head.html / tail.html / style.css / app.js
└── py.typed
tests/               32 条 unittest 测试 + _suites.py（故意做坏的套件素材）
```

## 数据流

1. `LiveReport.report()` 解析路径、打开文件、写页头；
2. `startTest()` 为当前用例建一个 `CaseData`，放进 `_store`；
3. 用例里的 `live_report.*` 往这个 `CaseData` 追加日志/截图/附件；
4. `stopTest()` 补状态、耗时、traceback，`render_case()` 渲染成一张卡并 flush；
5. `report()` 的 `finally` 写页尾和运行清单；
6. `read_report()` 从最终 HTML 里把 `rpt-run` 与 `rpt-case-json` 解析回来。

## 硬性约束（改代码前先确认不会破坏）

- **依赖**：不新增运行时依赖；构建/测试也不新增第三方包。
- **JSON 契约**：`v=1` 内的字段只做加法，不改名、不改含义；`nodeid` / `status` /
  `duration` / `error` / `traceback` / `skip_reason` / `logs` / `shots` /
  `attachments` 都要保留。
- **页面契约**：`app.js` 依赖 `data-rpt-status` / `data-rpt-name` /
  `data-rpt-duration` 和 `.rpt-case` / `.rpt-case-head` / `.rpt-case-body`；改
  `_render/case.py` 必须同步检查 `app.js` 与 `style.css`。
- **异常边界**：报告系统不能把异常抛进用户测试。唯一的例外是
  `live_report.save_image()` / `attach()` 找不到文件时的 `FileNotFoundError`。
  报告写不进去只告警并关闭报告，套件必须照常跑完。
- **stdout**：不接管 `sys.stdout`，用户 `print()` 留在终端。
- **范围**：当前不做 CLI、不做 `python -m unittest` 集成、不做 `resultclass`
  注入、不做主题切换、不做并发报告。
- **单实例单次**：一个 `LiveReport` 只驱动一次 `report()`，第二次调用抛
  `RuntimeError`。

## 代码约定

- 注释与 docstring 用中文；docstring 的 `Args` / `Returns` / `Raises` 小节沿用现有
  英文标题。
- 文件头保留 `@Time` / `@Author` / `@File` / `@Software` / `@Description`。
- 大段实现用 `# region ...` / `# endregion ...` 分段。
- 公开函数写类型注解；内部辅助函数用 `_` 前缀。
- 拼 HTML 一律走 `_render.esc()`；只有 `Span` 的内容允许原样嵌入。
- 写文件用 `newline="\n"`，避免 Windows 上产出 `\r\n`。

## 测试约定

- 测试文件在 `tests/`，用 `unittest`；用 `discover -s tests -t .` 运行。
- **不要把 `tests/_suites.py` 里的 TestCase 直接 import 进测试模块**：`unittest`
  的 `loadTestsFromModule` 会把模块命名空间里所有 TestCase 子类都收集进去，
  那些故意失败 / 抛 `KeyboardInterrupt` 的用例会污染外层测试。写成
  `from tests import _suites`，再用 `_suites.Xxx`。
- 新增或修改状态映射、中断处理、reader 行为时，必须补对应测试。
- 硬杀用子进程 + `os._exit()` 模拟；Ctrl+C 用用例内抛 `KeyboardInterrupt` 模拟。
- 测试只写临时目录，不碰仓库；跑完测试如果在意缓存，可清 `__pycache__`。

## 修改渲染层时

- 三个契约点要一起改：`_render/case.py`（HTML 结构）、`static/app.js`（选择器与
  data 属性）、`static/style.css`（类名）。
- 页面脚本必须留在页头：进程被强杀时页尾写不出来，筛选/展开等功能不能跟着丢。
- 不要加自动刷新；刷新会重置筛选、搜索和展开状态。
- 改完至少打开一份真实报告，检查筛选、搜索、展开、灯箱、明暗切换、页脚统计。
- 渲染层与 `pytest-live-report` 同源；如果两边都要改，注意同步。

## 发布流程

1. 同步改 `pyproject.toml` 的 `version` 与 `__init__.py` 的 `__version__`；
2. `uv build`，检查 wheel 里确实有 `_render/static/*` 与 `py.typed`；
3. 在临时 venv 里装 wheel 跑一次冒烟（`import` + 生成一份报告）；
4. `twine upload dist/*`（或 `uv publish`）；
5. **git 写操作（commit / push / tag）必须先得到用户明确允许**，不要自行执行。

## 已知坑

- 硬杀（IDE 停止 / `TerminateProcess`）后没有运行清单：`read_report()["manifest"]`
  为 `None`，但 `counts` / `cases` 仍然可用。
- Ctrl+C 会写页尾和 `exitstatus=2`，但执行到一半的用例不出卡。
- `nodeid` 相对当前工作目录生成；换个目录跑，`nodeid` 会变。
- 报告路径相对当前工作目录解析（`unittest` 没有 pytest 的 `rootdir` 概念）。
- 报告写不进去时 `report()` 返回 `None`，套件仍会跑完。
- Windows 控制台默认编码可能打印不了中文，脚本里可设 `PYTHONIOENCODING=utf-8`。
- 当前 32 条测试在 Python 3.12 上通过；发布前建议在 3.10 / 3.14 上再跑一次。
