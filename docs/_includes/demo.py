import unittest

from unittest_live_report import LiveReport, live_report


class TestArithmetic(unittest.TestCase):
    def test_addition(self) -> None:
        live_report.log("2 + 2 =", 2 + 2)
        self.assertEqual(2 + 2, 4)

    def test_intentional_failure(self) -> None:
        self.assertEqual(2 * 3, 7)

    @unittest.skip("Demonstrate a skipped test")
    def test_skipped(self) -> None:
        pass


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestArithmetic)
    result = LiveReport(suite)
    path = result.report(description="First report", filename="report", report_dir="reports")
    print(f"Report: {path}")
    print(f"Counts: {result.counts}")
