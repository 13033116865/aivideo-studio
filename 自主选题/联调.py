"""动画只走同级约定入口。对照分镜、回执、字幕和质检，不给模型任何进程权限。"""
from decimal import Decimal
import hashlib
import json
import os
import re
import signal
import subprocess

from 存档 import 根, 归档, 需, 核对或写, 此刻, 核路径, 读取, 指纹, 读表

动画 = 根 / "星球动画"
片区 = 动画 / "制作任务"
限次 = 2


def 解析回执(内容, 名):
    末行 = 内容.decode("utf8").strip().splitlines()
    需(末行, "动画未返回回执")
    数据 = json.loads(末行[-1])
    需(isinstance(数据, dict) and set(数据) == {"成片","摘要"} and
      数据["成片"] == f"星球动画/制作任务/{名}/成片.mp4" and
      re.fullmatch(r"[0-9a-f]{64}", 数据["摘要"]), "动画路径或摘要不符合约定")
    return 数据


def 核片(目录, 片, 摘要, 分, 回执=None, 只读=False):
    def 读(名):
        return 读取(片 / 名, 界=片区)
    清 = 读("交付.json")
    交 = json.loads(清)
    片件 = 片 / "成片.mp4"
    核路径(片件, 片区)
    需(片件.is_file() and 片件.stat().st_nlink == 1 and 1024 < 片件.stat().st_size <= 300000000,
      "成片缺失、链接异常或超限")
    with 片件.open("rb") as f:
        影 = hashlib.file_digest(f, "sha256").hexdigest()
    实 = dict(成片=str(片件.relative_to(根)), 摘要=影)
    需(回执 is None or 实 == 回执, "成片与动画回执不符")
    需(交["任务"] == 目录.name and 交["成片"] == 实["成片"] and 交["技术通过"] is True
      and 影 == 交["摘要"] == 交["文件"]["成片.mp4"], "动画交付未通过核对")
    需(1 <= len(交["文件"]) <= 80 and {"时间轴.json", "完整解码.log", "分镜核对.json"} <= 交["文件"].keys(),
      "交付清单不完整")
    总 = 0
    for 名, 哈希 in 交["文件"].items():
        需(名 and "/" not in 名 and 名 not in (".",".."), "交付清单路径不符")
        件 = 片 / 名
        核路径(件, 片区)
        需(件.is_file() and 件.stat().st_nlink == 1, "交付附属文件不完整")
        总 += 件.stat().st_size
        需(总 < 500000000, "交付总量异常")
        if 名 != "成片.mp4":
            with 件.open("rb") as f:
                需(hashlib.file_digest(f, "sha256").hexdigest() == 哈希, "交付附属文件指纹不符 " + 名)
    需(交["分镜摘要"] == 摘要 == 指纹(读取(目录 / "分镜.json")) and 交["较大"] == 分["较大"]
      and Decimal(str(交["约倍数"])) == Decimal(分["约倍数"]), "分镜或结论与交付不符")
    质, 字 = 读("质检.json"), 读("字幕.srt")
    需(指纹(质) == 交["文件"]["质检.json"] and 指纹(字) == 交["文件"]["字幕.srt"], "质检或字幕摘要不符")
    记录 = json.loads(质)
    需(记录["通过"] is True and 记录["检查"] and all(x is True for x in 记录["检查"].values())
      and 记录["解码帧数"] == 交["帧数"] > 0, "质检未通过")
    台词 = 字.decode("utf8").strip().split("\n\n")
    需([段.splitlines()[-1] for 段 in 台词] == [j["字幕"] for j in 分["镜头"]], "字幕与分镜不符")
    if 只读:
        return 实
    核对或写(目录 / "成片验收.json", {**实, "分镜摘要":摘要, "交付摘要":指纹(清),
           "字幕摘要":指纹(字), "质检摘要":指纹(质), "检查项数":len(记录["检查"]),
           "人工验收":"待本人完整视听，未评分"})
    return 实


def 调用(名):
    命令 = ["/bin/zsh", "-f", "星球动画/运行.command", "--任务", 名]
    环境 = {"PATH":"/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", "LANG":"zh_CN.UTF-8",
           "NO_PROXY":"*", "no_proxy":"*", "PYTHONDONTWRITEBYTECODE":"1"}
    with subprocess.Popen(命令, cwd=根, env=环境, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True) as 子:
        try:
            出, 错 = 子.communicate(timeout=390)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            if 子.poll() is None:
                os.killpg(子.pid, signal.SIGTERM)
            try:
                子.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(子.pid, signal.SIGKILL)
            raise ValueError("动画调用超时或中止，请核对动画运行记录") from None
        日志 = re.search(r"制作[0-9]+\.log", 错.decode("utf8","ignore"))
        if 日志:
            print("动画端日志 星球动画/运行记录/" + 日志[0], flush=True)
        需(子.returncode == 0, "动画端退出码 " + str(子.returncode) + "，保留原分镜")
        return 解析回执(出, 名)


def 交片(目录, 摘要, 分):
    名 = 目录.name
    需(re.fullmatch(r"任务[0-9a-f]{32}", 名), "非法任务名")
    片 = 片区 / 名
    核路径(片, 片区)
    if (目录 / "成片验收.json").exists():
        print("核对成片摘要、字幕和质检，复用已验收原件", flush=True)
        return 核片(目录, 片, 摘要, 分)
    if 片.exists():
        核片(目录, 片, 摘要, 分, 只读=True)
        for i in range(1, 限次 + 1):
            记 = 目录 / f"动画第{i}次调用.json"
            if 记.exists() and not (目录 / f"动画第{i}次失败.json").exists():
                需(读表(记)["分镜摘要"] == 摘要, "上次动画输入已变")
                已回 = 目录 / f"动画第{i}次回执.json"
                print("恢复已交付的同名任务，跳过重复调用", flush=True)
                return 核片(目录, 片, 摘要, 分, 读表(已回) if 已回.exists() else None)
        print("接收同名交付，请动画端核对复用", flush=True)
    入口 = 动画 / "运行.command"
    核路径(入口, 动画)
    需(入口.is_file(), "动画入口尚未就绪，策划已保留。就绪后用 --恢复 加任务号")
    for i in range(1, 限次 + 1):
        记 = 目录 / f"动画第{i}次调用.json"
        if 记.exists():
            需((目录 / f"动画第{i}次失败.json").exists(), "上次动画结果未知，先核查同名成片，避免重复制作")
            continue
        归档(记, dict(时间=此刻(), 任务=名, 分镜摘要=摘要, 入口摘要=指纹(读取(入口, 界=动画))))
        try:
            回 = 调用(名)
            归档(目录 / f"动画第{i}次回执.json", 回)
            return 核片(目录, 片, 摘要, 分, 回)
        except (ValueError, OSError, KeyError, TypeError, IndexError) as 错:
            归档(目录 / f"动画第{i}次失败.json", dict(时间=此刻(), 错误类别=type(错).__name__))
            raise
    raise ValueError("动画已达两次上限，保留现场")
