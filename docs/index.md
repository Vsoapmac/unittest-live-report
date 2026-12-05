---
layout: default
title: unittest-live-report
lang: zh-CN
---

<nav aria-label="文档语言">
  <span aria-current="page">中文</span> /
  <a data-language-switch href="{{ '/en/' | relative_url }}" lang="en" hreflang="en">English</a>
</nav>
<script src="{{ '/assets/language.js' | relative_url }}" defer></script>

# unittest-live-report

[简介](#intro) · [安装](#install) · [快速上手](#quick-start) · [API 用法](#api-reference)

## 简介 {#intro}

`unittest-live-report` 给 Python 标准库的 `unittest` 生成一份独立的 HTML 报告。每跑完一条用例，就写入一张卡片；测试还在运行时，手动刷新浏览器就能看到新结果。报告可以按状态筛选，也可以展开失败用例查看异常详情。

[打开示例报告]({{ '/demo-report.html' | relative_url }})，看看通过、失败和跳过的用例如何显示。报告界面标签是英文，文档切换语言不会改变报告界面。

## 安装 {#install}

需要 Python 3.10 或更新版本。打开终端，先检查版本，再从 PyPI 安装：

```console
python --version
python -m pip install unittest-live-report
```

如果你的系统用 `python3` 启动 Python，把本文命令里的 `python` 都改成 `python3`。安装和运行请使用同一个解释器。这个库没有第三方运行时依赖。

## 快速上手 {#quick-start}

### 1. 新建示例脚本 {#create-demo}

不需要克隆仓库。在一个空目录里新建 `demo.py`，复制下面的代码。示例有三条用例：一条通过、一条故意失败、一条跳过。

```python
{% include demo.py %}
```

### 2. 运行并打开报告 {#run-demo}

在终端进入 `demo.py` 所在的目录，运行：

```console
python demo.py
```

用浏览器打开 `reports/report.html`。终端会打印报告的绝对路径和计数；你会看到 `passed`、`failed`、`skipped` 各为 `1`。失败是演示的一部分，不代表安装有问题。若没有生成报告，先查看终端的写入告警，并确认当前目录可写。

### 3. 接入已有用例 {#existing-tests}

如果测试已经放在 `tests/` 目录、文件名形如 `test_*.py`，可以在项目根目录运行下面的脚本。这里用 `discover()` 代替示例里从单个测试类加载用例的那一行：

```python
import unittest

from unittest_live_report import LiveReport

suite = unittest.defaultTestLoader.discover("tests")
LiveReport(suite).report(report_dir="reports")
```

本库没有命令行入口；只安装库、照常运行 `python -m unittest` 不会自动生成报告。

## API 用法 {#api-reference}

下面接着用快速上手的 `demo.py`。你可以从想做的事开始：[生成报告](#live-report)、[给用例添加内容](#case-content)，或[从 HTML 读回结果](#read-report)。

### 用 `LiveReport(suite)` 准备要运行的用例 {#live-report}

先用 `unittest` 把测试装进一个 `TestSuite`，再把它交给 `LiveReport`。在 `demo.py` 底部，下面两行只准备套件和报告对象，还不会运行测试：

```python
suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestArithmetic)
result = LiveReport(suite)
```

如果要运行另一组用例，重新加载套件，再创建一个新的 `LiveReport`。同一个实例调用两次 `.report()` 会抛出 `RuntimeError`。

#### 用 `.report()` 运行测试并指定保存位置 {#report-options}

想把报告保存为 `reports/arithmetic.html`？把 `demo.py` 底部调用 `result.report(...)` 的那一行换成下面这段，再运行 `python demo.py`：

```python
path = result.report(
    description="Arithmetic checks",
    filename="arithmetic",
    report_dir="reports",
)
```

打开 `reports/arithmetic.html`，页面标题会显示 `Arithmetic checks`。`filename` 会自动补 `.html`，`report_dir` 相对于运行脚本的目录，目标目录不存在时会尝试创建。不传参数时，默认在当前目录写 `report.html`，标题为 `unittest report`。旧写法 `log_path` 也能指定目录；同时传了 `report_dir` 时，以后者为准。

`path` 是报告的绝对 `pathlib.Path`。如果无法创建文件或写入页头，库会告警并返回 `None`，测试仍会继续执行；后续写入失败则可能留下不完整的报告。

#### 查看测试统计和成功状态

调用 `.report()` 后，`result.counts` 可取到总数、通过数、失败数和跳过数。若想让自动化脚本在测试失败时以非零退出码结束，可在报告生成后添加：

```python
print(result.counts)
raise SystemExit(0 if result.wasSuccessful() else 1)
```

用快速上手的示例试跑时，因为有一条故意失败的测试，`wasSuccessful()` 会返回 `False`，这段代码会让进程以 `1` 退出。不加这一行时，`.report()` 不会因为测试失败而自动改变进程退出码。

### 给用例卡片添加内容 {#case-content}

`demo.py` 已经导入 `live_report`。下面的片段都可以放进 `TestArithmetic.test_addition()`，加在断言之前；每次改完重新运行 `python demo.py`，再到报告里展开 `test_addition` 对应的卡片。除了 `span_html()` 可以先在用例外构造，其余方法都需要在 `LiveReport` 正在运行的用例里调用，否则只会告警，不会写入内容。

#### 用 `log()` 记录中间值 {#log}

想记录计算的输入和结果，把用例里原来的 `live_report.log(...)` 那行换成：

```python
live_report.log("Input:", 2, 2, "Result:", 2 + 2)
```

卡片的 **Log** 会出现 `Input: 2 2 Result: 4`。参数用空格连接；值里有换行时会分成多行。`print()` 的输出只留在终端。

#### 用 `span_html()` 突出日志中的值 {#span-html}

如果想让结果 `4` 在日志里以粗体、等宽字体显示，把记录结果的那一行改成：

```python
value = live_report.span_html(2 + 2, bold=True, code=True)
live_report.log("Result:", value)
```

`span_html()` 返回的是一个 `Span`，不会单独写一行日志；把它传给 `log()` 才会出现在卡片里。只想加粗时，省略 `code=True` 即可。

#### 用 `case_name()` 改卡片标题 {#case-name}

默认标题是测试方法名，例如 `test_addition`。如果希望同事一眼看懂这条测试在检查什么，在用例里加一行：

```python
live_report.case_name("Adding two numbers")
```

重新打开报告，卡片标题会变成 `Adding two numbers`，Python 里的测试方法名不变。

#### 用 `case_desc()` 补充验证内容 {#case-desc}

如果想写清楚预期结果，在用例里加上：

```python
live_report.case_desc("Verify that 2 + 2 equals 4.")
```

这句话会替换卡片上默认取自测试方法的文档字符串的描述；它不会改动标题。

#### 用 `save_image()` 把图片放进卡片 {#save-image}

先把一张 PNG 图片命名为 `example.png`，放在 `demo.py` 旁边。用例里加上：

```python
live_report.save_image("example.png", caption="Example image")
```

展开卡片就能看到图片和图注；不需要图注可以省略 `caption`。图片已经嵌入 HTML，不用把原图和报告一起发给别人。

#### 用 `attach()` 提供可下载的文件 {#attach}

在 `demo.py` 旁边新建 `calculation.txt`，里面写一行 `2 + 2 = 4`。接着在用例里添加：

```python
live_report.attach("calculation.txt", caption="Calculation details")
```

展开卡片后，可以从附件链接下载这份文件。图片和附件的相对路径都从运行脚本时的当前目录解析；路径不是现有文件时，相应调用会抛出 `FileNotFoundError`。因为内容会嵌进 HTML，分享报告前请检查是否含有敏感数据。

### 用 `read_report()` 读取计数和失败用例 {#read-report}

`path` 可传字符串或 `pathlib.Path`。返回一个字典，其中 `manifest` 是运行清单，`counts` 是从已写入的用例重新统计的计数，`cases` 按报告中的顺序列出用例记录。

运行完快速上手的示例后，在 `demo.py` 旁边新建 `inspect_report.py`，粘贴以下代码，再运行 `python inspect_report.py`。如果你在前面改了报告文件名，把下面的路径改成 `reports/arithmetic.html`。

```python
from unittest_live_report import read_report

data = read_report("reports/report.html")
print("Counts:", data["counts"])
for case in data["cases"]:
    if case["status"] == "failed":
        print(case["nodeid"], case["error"])
```

你会看到通过、失败、跳过各一条的统计，以及故意失败的那条用例和 `AssertionError: 6 != 7`。

- 清单里的 `exitstatus`：`0` 表示没有失败，`1` 表示有失败，`2` 表示被 `Ctrl+C` 中断。它不是 Python 进程的退出码。
- 进程被强制终止时，已经写完的用例仍可读取；如果有用例但来不及写运行清单，`manifest` 为 `None`。如果连第一条用例都没写完，文件中可能没有可读的报告数据。
- 路径不存在会抛出 `FileNotFoundError`。文件中没有报告数据块，或其中的 JSON 损坏，会抛出 `ValueError`。
