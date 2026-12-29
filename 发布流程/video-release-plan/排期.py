"""离线生成四集排期。仅使用 Python 3.9+ 标准库。"""
import argparse
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

STATES = {"草稿", "提交中", "已受理", "已预约", "审核中", "已发布", "失败", "未知"}


def digest(path):
    h = hashlib.sha256()
    if not Path(path).is_file() or not Path(path).stat().st_size:
        raise ValueError("需要非空普通文件")
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def plan(day, times, channels, paths, receipts, zone="Asia/Shanghai"):
    if not channels or len(set(channels)) != len(channels) or any(
        not re.fullmatch(r"[\w-]{1,32}", c) for c in channels
    ):
        raise ValueError("渠道别名为空、重复或格式无效")
    date = dt.date.fromisoformat(day)
    tz = ZoneInfo(zone)
    if len(times) != 4 or any(not re.fullmatch(r"[0-2]\d:[0-5]\d", t) for t in times):
        raise ValueError("需要四个 HH:MM 时间")
    stamps = [dt.datetime.combine(date, dt.time.fromisoformat(t), tz) for t in times]
    if sorted(set(stamps)) != stamps:
        raise ValueError("四档时间必须严格递增")
    for stamp in stamps:
        if stamp.replace(fold=0).utcoffset() != stamp.replace(fold=1).utcoffset():
            raise ValueError("夏令时切换导致时间不存在或不唯一")
    ids = [digest(p) for p in paths]
    if len(ids) != 4 or len(set(ids)) != 4:
        raise ValueError("需要四个内容不同的文件")
    history = {}
    for row in receipts:
        key = (row["渠道"], row["摘要"])
        if not re.fullmatch("[0-9a-f]{64}", key[1]) or row["状态"] not in STATES:
            raise ValueError("回执摘要或状态无效")
        if key in history:
            raise ValueError("同稿存在多条回执，请合并核实后再运行")
        history[key] = row["状态"]
    return [dict(集数=i, 时间=stamp.isoformat(), 渠道=c, 摘要=h,
                 状态=history.get((c, h), "未匹配"),
                 建议="只查原稿" if (c, h) in history else "先查平台与授权")
            for i, (stamp, h) in enumerate(zip(stamps, ids), 1) for c in channels]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("日期")
    p.add_argument("视频", nargs=4, type=Path)
    p.add_argument("--渠道", nargs="+", required=True)
    p.add_argument("--时间", nargs=4, default=["10:00", "12:30", "17:00", "21:00"])
    p.add_argument("--时区", default="Asia/Shanghai")
    p.add_argument("--回执", type=Path)
    a = p.parse_args()
    records = json.loads(a.回执.read_text(encoding="utf-8")) if a.回执 else []
    if not isinstance(records, list):
        p.error("回执必须是 JSON 数组")
    print(json.dumps(plan(a.日期, a.时间, a.渠道, a.视频, records, a.时区),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
