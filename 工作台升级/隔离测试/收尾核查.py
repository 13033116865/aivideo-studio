"""只读检查指定的隔离目录及配置、缓存和锁标记。不会判断进程归属。"""
from pathlib import Path
import json
import os
import re
import stat
import sys

BASE = Path("/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/工作台升级/隔离测试")
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def status(parent, name):
    try:
        mode = os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode
    except FileNotFoundError:
        return "不存在"
    except OSError:
        return "无法核实"
    if stat.S_ISLNK(mode):
        return "链接（未跟随）"
    return "目录" if stat.S_ISDIR(mode) else "非目录"


def report(parent, name):
    result = {"名称": name, "状态": status(parent, name)}
    if result["状态"] != "目录":
        return result
    try:
        folder = os.open(name, FLAGS, dir_fd=parent)
        try:
            for key in ("配置", "缓存"):
                result[key] = status(folder, key)
            if result["配置"] == "目录":
                profile = os.open("配置", FLAGS, dir_fd=folder)
                try:
                    result["锁标记"] = status(profile, "SingletonLock")
                finally:
                    os.close(profile)
        finally:
            os.close(folder)
    except OSError:
        result["状态"] = "无法核实"
    return result


def main(names):
    if not names or len(names) > 32 or any(
        not re.fullmatch(r"临时浏览器[A-Za-z0-9_-]{6}", name) for name in names
    ):
        print("只读用法：收尾核查.py 临时浏览器加六位编号，每次最多 32 项。", file=sys.stderr)
        return 2
    try:
        if Path(__file__).absolute() != BASE / "收尾核查.py" or Path(__file__).resolve(strict=True) != BASE / "收尾核查.py":
            return 2
        parent = os.open(BASE, FLAGS)
        try:
            items = [report(parent, name) for name in names]
        finally:
            os.close(parent)
    except OSError:
        print("无法核实指定目录。", file=sys.stderr)
        return 2
    print(json.dumps({"模式": "只读", "进程状态": "未查询，锁标记不能证明进程归属或存活", "条目": items}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
