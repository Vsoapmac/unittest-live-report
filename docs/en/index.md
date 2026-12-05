---
layout: default
title: unittest-live-report
lang: en
---

<nav aria-label="Documentation language">
  <a data-language-switch href="{{ '/' | relative_url }}" lang="zh-CN" hreflang="zh-CN">中文</a> /
  <span aria-current="page">English</span>
</nav>
<script src="{{ '/assets/language.js' | relative_url }}" defer></script>

# unittest-live-report

[Introduction](#intro) · [Installation](#install) · [Quick start](#quick-start) · [How to use each API](#api-reference)

## Introduction {#intro}

`unittest-live-report` writes a self-contained HTML report for Python's built-in `unittest` module. It adds one card as each test finishes. Refresh the browser while your tests are running to see new results. Filter the report by status or expand a failed test to see the traceback.

[Open the sample report]({{ '/demo-report.html' | relative_url }}) to see how passed, failed, and skipped tests appear. The report's interface labels are in English regardless of the documentation language.

## Installation {#install}

You need Python 3.10 or later. Open a terminal, check your version, and install the package from PyPI:

```console
python --version
python -m pip install unittest-live-report
```

If your system uses `python3`, replace `python` with `python3` in these and the following commands. Use the same interpreter to install and run the package. There are no third-party runtime dependencies.

## Quick start {#quick-start}

### 1. Create a demo script {#create-demo}

You do not need to clone the repository. Create `demo.py` in an empty directory and paste the following code. It runs one passing test, one deliberately failing test, and one skipped test.

```python
{% include demo.py %}
```

### 2. Run the script and open the report {#run-demo}

From the directory containing `demo.py`, run:

```console
python demo.py
```

Open `reports/report.html` in your browser. The terminal prints the report's absolute path and the counts; `passed`, `failed`, and `skipped` should each be `1`. The failure is intentional and does not indicate an installation problem. If the file is missing, check the terminal for write warnings and make sure the current directory is writable.

### 3. Run an existing test suite {#existing-tests}

If your existing test files are named `test_*.py` and live under `tests/`, run the following script from your project's root. Here `discover()` replaces the line that loads tests from a single class:

```python
import unittest

from unittest_live_report import LiveReport

suite = unittest.defaultTestLoader.discover("tests")
LiveReport(suite).report(report_dir="reports")
```

This library has no command-line entry point. Installing it and running `python -m unittest` as usual will not generate a report.

## How to use each API {#api-reference}

These examples build on `demo.py` from the quick start. Jump to what you want to do: [generate a report](#live-report), [add content to a test card](#case-content), or [read results from HTML](#read-report).

### Use `LiveReport(suite)` to prepare a test suite {#live-report}

Use `unittest` to collect your tests into a `TestSuite`, then pass it to `LiveReport`. These two lines from the bottom of `demo.py` set up the suite and the report object without running any tests:

```python
suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestArithmetic)
result = LiveReport(suite)
```

To run another set of tests, load a fresh suite and create a new `LiveReport`. Calling `.report()` twice on the same instance raises `RuntimeError`.

#### Use `.report()` to run tests and choose an output path {#report-options}

To save the report as `reports/arithmetic.html`, replace the `result.report(...)` call in `demo.py` with the following and run `python demo.py` again:

```python
path = result.report(
    description="Arithmetic checks",
    filename="arithmetic",
    report_dir="reports",
)
```

Open `reports/arithmetic.html` to see the title `Arithmetic checks`. The `.html` suffix is added automatically. A relative `report_dir` is resolved from the directory where you run the script, and the library attempts to create a missing output directory. With no arguments, it writes `report.html` in the current directory and uses the title `unittest report`. `log_path` is an older name for the output directory; if you supply both, `report_dir` takes precedence.

`path` is an absolute `pathlib.Path`. If the library cannot create the file or write the header, it warns and returns `None`, but the tests still run. A later write failure can leave a partial report.

#### Check the test counts and whether the run succeeded

After `.report()`, `result.counts` contains the total, passed, failed, and skipped counts. If you want an automation job to exit with a nonzero status on test failure, add this after the report call:

```python
print(result.counts)
raise SystemExit(0 if result.wasSuccessful() else 1)
```

In the quick-start demo, the intentionally failing test makes `wasSuccessful()` return `False`, so the snippet exits with `1`. Without the `SystemExit` line, `.report()` does not set the process exit code when a test fails.

### Add content to a test card {#case-content}

`demo.py` already imports `live_report`. Put the snippets below in `TestArithmetic.test_addition()`, before the assertion. Run `python demo.py` after each change and expand the card for that test. You can create a `span_html()` fragment outside a test, but calling any of the other methods without an active `LiveReport` test produces a warning and discards the content.

#### Use `log()` to record intermediate values {#log}

To record the inputs and the result, replace the original `live_report.log(...)` line in `test_addition()` with:

```python
live_report.log("Input:", 2, 2, "Result:", 2 + 2)
```

Look for `Input: 2 2 Result: 4` under **Log** in the card. Arguments are joined with spaces, and embedded newlines create separate log lines. `print()` output stays in the terminal.

#### Use `span_html()` to highlight part of a log line {#span-html}

To show the result `4` in bold monospace, replace the log call with:

```python
value = live_report.span_html(2 + 2, bold=True, code=True)
live_report.log("Result:", value)
```

`span_html()` returns a `Span`; it does not write a log line on its own. Pass the fragment to `log()` to display it. Omit `code=True` if you only want bold text.

#### Use `case_name()` to rename a card {#case-name}

The card title defaults to the test method name, such as `test_addition`. Add this line to give it a title that explains the test:

```python
live_report.case_name("Adding two numbers")
```

On the next run, the card title changes to `Adding two numbers`. The Python method name stays the same.

#### Use `case_desc()` to explain what the test checks {#case-desc}

Add a sentence describing the expected result:

```python
live_report.case_desc("Verify that 2 + 2 equals 4.")
```

This sentence replaces the card description, which normally comes from the test method's docstring. It does not change the title.

#### Use `save_image()` to show an image in a card {#save-image}

Place a PNG named `example.png` next to `demo.py`, then add this to the test:

```python
live_report.save_image("example.png", caption="Example image")
```

Expand the card to see the image and its caption. If you do not need a caption, omit it. The image is embedded in the HTML, so you do not need to share the original file separately.

#### Use `attach()` to make a file downloadable {#attach}

Create `calculation.txt` next to `demo.py`, add the line `2 + 2 = 4`, then call:

```python
live_report.attach("calculation.txt", caption="Calculation details")
```

Expand the card to download the file. Both image and attachment paths are resolved relative to the directory where you run the script. If the path does not point to an existing file, the corresponding call raises `FileNotFoundError`. Check for sensitive data before sharing a report; the files are embedded in the HTML.

### Use `read_report()` to find counts and failed tests {#read-report}

Pass a string or `pathlib.Path`. The returned dictionary contains `manifest` (run metadata), `counts` (totals calculated from the cases written to the file), and `cases` (case records in report order).

After running the quick-start demo, create `inspect_report.py` next to `demo.py`, paste the following code, and run `python inspect_report.py`. If you changed the report filename in the earlier example, use `reports/arithmetic.html` below.

```python
from unittest_live_report import read_report

data = read_report("reports/report.html")
print("Counts:", data["counts"])
for case in data["cases"]:
    if case["status"] == "failed":
        print(case["nodeid"], case["error"])
```

You should see one passed, one failed, and one skipped test, followed by the intentionally failing test and `AssertionError: 6 != 7`.

- The manifest's `exitstatus` is `0` for no failures, `1` for failures, or `2` for a run interrupted by `Ctrl+C`. This is not the Python process exit code.
- If the process is forcibly killed, cases already written can still be read. If there are case records but no run manifest, `manifest` is `None`. If the process stops before writing the first case, there may be no report data to read.
- A missing path raises `FileNotFoundError`. Files with no report data blocks or with broken report JSON raise `ValueError`.
