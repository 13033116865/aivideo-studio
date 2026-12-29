"""本人本机非商业私用。只分发完整主题，生产由原项目持锁。"""
import argparse
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

本处 = Path(__file__).resolve().parent
根 = 本处.parent
sys.path.insert(0, str(本处))
from 回执 import 文件, 指纹, 需, 核对


def 原协议():
    d = 根 / "分类制作/统一入口"
    for 名, 值 in (
        ("调度.py", "a041a7a1ceb0b7ba4ab348706ec52512e1e6eee85a10223bd005142e2c4026db"),
        ("运行.command", "a0ed481c624b556caee5a5d501ff0c8abbd185081e6667d3918a209e9982d708"),
        ("协议摘要.json", "dc8c3785635973daceab3bde74767de3f55077b7271248a3e110b869d4839a21"),
    ):
        需(指纹(d / 名) == 值, f"旧入口 {名} 已变更，需重新核对协议")
    引用 = importlib.util.spec_from_file_location("原调度", d / "调度.py")
    模块 = importlib.util.module_from_spec(引用)
    引用.loader.exec_module(模块)
    return 模块


def 参数(argv, 旧):
    p = argparse.ArgumentParser(prog="zsh 主题制作/运行.command", allow_abbrev=False,
        description="仅本人本机私用。省略 --预检 会交给原程序制作，行星新题可能启动本机推理。",
        epilog="支持原六题、两颗行星的平均半径或公转周期、Pillow 补边、PyYAML safe_load。例：--主题 'Pillow' --预检")
    p.add_argument("--主题", action=旧.单次, required=True, metavar="完整题目")
    p.add_argument("--类型", action=旧.单次, metavar="分类", help="可省略，使用原五类及别名")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--演练", action=旧.单次, nargs=0, help="仅原教学、画中画、企业宣传的内部原创演练")
    g.add_argument("--清单", action=旧.单次, metavar="相对路径", help="上述三类的已核权清单")
    p.add_argument("--预检", action=旧.单次, nargs=0, help="只检题目和离线证据，不建任务、不推理、不渲染")
    if len(argv) > 1 and any(v in ("-h", "--help") for v in argv):
        p.error("帮助需单独使用")
    return p.parse_args(argv)


前缀 = r"(?:(?:GitHub *)?开源项目(?:解说|研读|讲解)?|GitHub(?: *项目解说)?|开源研读|解说|讲解|介绍|研读|解读|讲讲|介绍开源项目|讲解开源项目)"
开源题 = {
    "Pillow": r"(?:python-pillow/)?Pillow(?: *(?:的 *)?(?:ImageOps\.)?pad(?: *补边)?| *(?:如何|怎么)?把横图做成方形封面| *横图做方形封面，灯塔去哪了| *补边)?",
    "PyYAML": r"(?:yaml/)?PyYAML(?: *(?:的 *)?safe_load(?: *调用了谁| *调用链)?)?",
}


def 选择(a, 旧):
    需(len(a.主题) <= 160, "主题过长")
    if any(re.fullmatch(式, a.主题) for 式 in 旧.题式.values()):
        名 = 旧.识别(a)
        附 = ["--主题", a.主题]
        证 = {"演练": bool(a.演练)}
        if a.类型:
            附.extend(["--类型", a.类型])
        if a.演练:
            附.append("--演练")
        if a.清单:
            证["清单摘要"] = 旧.查清单(名, a.清单)
            附.extend(["--清单", a.清单])
        if a.预检:
            附.append("--预检")
        return 名, 证, ["/bin/zsh", "-f", str(旧.本处 / "运行.command"), *附]

    需(not (a.演练 or a.清单), "此题不接收演练或清单，仅原教学、画中画、企业宣传支持")
    命中 = [名 for 名, 式 in 开源题.items()
          if re.fullmatch(rf"(?:{前缀} *[·：:]? *)?(?:Python +)?{式}[?？]?", a.主题, re.I | re.A)]
    if 命中:
        需(len(命中) == 1, "开源题目有歧义")
        名, 类, 目录 = 命中[0], "GitHub项目", "开源研读"
    else:
        需(not re.search("[a-zA-Z]", a.主题), "主题未支持或有歧义，详见主题制作/使用说明.md")
        名, 类, 目录 = "行星", "科学科普", "自主选题"
    需(not a.类型 or 旧.别名.get(a.类型.casefold()) == 类, f"类型不支持或与主题冲突，此题属于{类}")
    入口 = 文件(根 / 目录 / "运行.command")
    策略 = "(version 1)(allow default)(deny file-write*)(deny network*)"
    校 = ["/usr/bin/sandbox-exec", "-p", 策略, sys.executable, "-I", "-B",
         str(文件(本处 / "只读核验.py")), 名, a.主题]
    r = subprocess.run(校, cwd=根, env=旧.环境, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       check=True, timeout=25)
    证 = json.loads(r.stdout)
    if 名 == "行星":
        文件(根 / "星球动画/运行.command")
        附 = ["--主题", a.主题]
    else:
        附 = ["制作", 证["仓库"], "--提交", 证["提交"], "--入口", 证["入口"]]
    return 名, 证, ["/bin/zsh", "-f", str(入口), *附]


def 执行(命令, 环境):
    # 实时继承标准错误。内存只留有限的回执行，截断或多份结果由核对端拒绝。
    行 = []
    with subprocess.Popen(命令, cwd=根, env=环境, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") as 子:
        for x in 子.stdout:
            print(x, end="", flush=True)
            if x.startswith(("任务编号 ", "处理 ", "目录 ", "完成 ", "{")) and len(行) <= 32:
                行.append(x.rstrip("\r\n")[:4096])
    return 子.returncode, 行


def 返回码(n):
    return n if n >= 0 else 128 - n


def 制作(名, 题, 证, 命令, 环境):
    目录 = 本处 / "记录"
    需(目录.resolve(strict=True) == 目录 and 目录.is_dir(), "记录目录异常")
    现在 = datetime.now().astimezone()
    路 = 目录 / ("分发" + 现在.strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:8] + ".json")
    记 = dict(时间=现在.isoformat(timespec="seconds"), 线路=名, 主题=题, 依据=证, 状态="未确认交付")
    with 路.open("x", encoding="utf-8") as f:
        try:
            码, 行 = 执行(命令, 环境)
            记["下游退出码"] = 码
            if 码:
                print(f"原入口退出 {码}，未确认交付，不自动重试。", file=sys.stderr)
                return 返回码(码)
            需(len(行) <= 32, "回执过多")
            成果 = 核对(名, 题, 证, 行)
            记.update(状态="技术核对通过", **成果)
        finally:
            print(json.dumps(记, ensure_ascii=False, indent=2), file=f)
            print("分发记录", 路.relative_to(根), flush=True)
    print(json.dumps(成果, ensure_ascii=False))
    return 0


def 调度(argv):
    旧 = 原协议()
    a = 参数(argv, 旧)
    名, 证, 命令 = 选择(a, 旧)
    需(all(type(x) is str and x for x in 命令), "分发参数为空")
    if a.预检:
        if 名 in 旧.线路:
            需(命令[-1] == "--预检", "缺少预检标志")
            return 返回码(subprocess.run(命令, cwd=根, env=旧.环境, stdin=subprocess.DEVNULL, timeout=110).returncode)
        print(f"预检通过 · {名} · 仅离线证据，未建任务、未推理、未渲染")
        print(json.dumps(证, ensure_ascii=False))
        return 0
    return 制作(名, a.主题, 证, 命令, 旧.环境)


if __name__ == "__main__":
    try:
        sys.exit(调度(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.TimeoutExpired:
        print("只读检查超时，未确认交付。", file=sys.stderr)
        sys.exit(124)
    except subprocess.CalledProcessError as e:
        print("核验程序未通过，未确认交付。", file=sys.stderr)
        sys.exit(返回码(e.returncode))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError, ImportError, ArithmeticError) as e:
        print(f"停止 · {e} · 未确认交付", file=sys.stderr)
        sys.exit(2)
