"""从仓库根目录运行 python3 -B 发布流程/核对排期.py。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import unittest

plan = runpy.run_path(str(Path(__file__).parent / "video-release-plan/排期.py"))["plan"]


class Tests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.files = [Path(root.name) / str(n) for n in range(4)]
        for p in self.files:
            p.write_text(p.name)

    def run_plan(self, records=(), day="2030-01-02", channels=("甲", "乙")):
        return plan(day, ["10:00", "12:30", "17:00", "21:00"], channels, self.files, records)

    def test_matrix(self):
        rows = self.run_plan()
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[-1]["时间"], "2030-01-02T21:00:00+08:00")

    def test_other_day(self):
        old = dict(self.run_plan()[0], 状态="未知")
        result = self.run_plan([old], "2030-01-03")
        self.assertEqual(result[0]["建议"], "只查原稿")
        self.assertEqual(result[1]["建议"], "先查平台与授权")
        with self.assertRaises(ValueError):
            self.run_plan([old, old])

    def test_same_media(self):
        self.files[1].write_bytes(self.files[0].read_bytes())
        with self.assertRaises(ValueError):
            self.run_plan()

    def test_other_errors(self):
        with self.assertRaises(ValueError):
            self.run_plan(channels=["甲", "甲"])
        self.files[0].write_bytes(b"")
        with self.assertRaises(ValueError):
            self.run_plan()


if __name__ == "__main__":
    unittest.main()
