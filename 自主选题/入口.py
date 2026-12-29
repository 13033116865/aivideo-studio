"""项目根目录的一条命令。"""
import argparse
import fcntl
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from 存档 import 核路径, 任务区, 根, 需, 读表, 指纹, 读取
from 策划 import 制作, 选版本, 适配, 适配号, 选案


def 运行():
    p = argparse.ArgumentParser(description="本人本机私用。两颗行星的平均半径或恒星公转周期比较。", allow_abbrev=False)
    组 = p.add_mutually_exclusive_group(required=True)
    组.add_argument("--主题", metavar="中文题目")
    组.add_argument("--恢复", metavar="任务编号")
    p.add_argument("--仅策划", action="store_true", help="验收分镜后停止")
    需(sum(x.split("=",1)[0] in ("--主题","--恢复") for x in sys.argv[1:]) == 1, "须指定唯一主题或恢复编号")
    a = p.parse_args()
    核路径(任务区)
    if a.恢复 is not None:
        需(re.fullmatch("任务[0-9a-f]{32}", a.恢复), "任务编号格式错误")
        题 = 读表(任务区 / a.恢复 / "选题.json")["主题"]
    else:
        题 = a.主题.strip(" 　")
    选案(题)
    名 = 选版本(题, a.恢复)
    目录 = 任务区 / 名
    核路径(目录)
    print("处理", 名, flush=True)
    fd = os.open(任务区, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        目录.mkdir(exist_ok=True)
        分 = 适配(目录, 题) if 名 == 适配号(题) else 制作(目录, 题)
        输出 = {"任务":名, "分镜":str((目录 / "分镜.json").relative_to(根)),
              "分镜摘要":指纹(读取(目录 / "分镜.json"))}
        if not a.仅策划:
            from 联调 import 交片
            输出.update(交片(目录, 输出["分镜摘要"], 分))
        print(json.dumps(输出, ensure_ascii=False), flush=True)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        运行()
    except BlockingIOError:
        sys.exit("停止，已有任务在运行。")
    except KeyboardInterrupt:
        sys.exit("已停止，已归档步骤保留。")
    except (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError, ImportError) as 错:
        sys.exit("停止，" + (str(错) if type(错) is ValueError else "文件、接口或证据异常 " + type(错).__name__))
