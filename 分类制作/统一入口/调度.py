"""本机本人私用评估。只对已核实的题目、协议与校验程序分发。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

本处 = Path(__file__).resolve().parent
项目 = 本处.parents[1]
环境 = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "zh_CN.UTF-8",
      "PYTHONDONTWRITEBYTECODE": "1", "LANGSMITH_TRACING": "false"}
类别 = {
    "科学科普": ("科技知识科普", "科技科普", "科普", "科学", "科普视频"),
    "GitHub项目": ("GitHub", "GitHub 项目", "GitHub项目解说", "GitHub 项目解说", "GitHub 开源项目解说",
                 "GitHub开源项目解说", "开源项目", "开源解说", "开源项目解说"),
    "教育教学": ("教学", "教育", "教学视频", "教程"),
    "数字人画中画": ("画中画", "数字人", "数字人/画中画", "数字人讲解"),
    "企业宣传": ("企业商业宣传片", "企业商业宣传", "企业宣传片", "品牌宣传", "品牌宣传片", "企业"),
}
别名 = {k.casefold(): 名 for 名, 别 in 类别.items() for k in (名, *别)}
# 只匹配完整题目。前两列是对外类别和项目内生产启动器。
线路 = {
    "月球": ("科学科普", "代码库/启动.command"),
    "四季": ("科学科普", "跨主题验证/运行.command"),
    "Requests": ("GitHub项目", "跨主题验证/运行.command"),
    "教育教学": ("教育教学", "分类制作/教育教学/运行.command"),
    "画中画": ("数字人画中画", "分类制作/画中画/运行.command"),
    "企业宣传": ("企业宣传", "分类制作/企业宣传/运行.command"),
}
题式 = {
    "月球": r"(?:月球也?会自转吗|月球为什么总是同一面朝向地球|月相周期为什么比公转长|月球同步自转)[？?]?",
    "四季": r"(?:为什么会有四季|四季是怎么形成的|地轴倾角与四季|[南北]纬(?:2[5-9]|[34][0-9]|5[0-5])度的(?:春分昼长|四季))[？?]?",
    "Requests": (r"(?ai:(?:GitHub 开源项目解说 · )?Python Requests ?(?:如何把参数变成网址|参数)"
                 r"|Requests(?: 查询参数| 参数| 同名标签| 请求准备)?)[？?]?"
                 r"(?: 示例[=＝][A-Za-z]{1,7} [A-Za-z]{1,7})?"),
    "教育教学": r"(?:用电子表格计算平均数|电子表格求平均数|用电子表格求平均数)(?: 数据=[0-9]{1,2}(?:[,，][0-9]{1,2}){3})?",
    "画中画": r"影子为什么会变长",
    "企业宣传": r"弧汐光影海报台",
}
材料 = {
    "教育教学": ("练习资料", "四日内部练习数据及已核准的练习页"),
    "画中画": ("素材", "本人授权的讲解视频、主画面、补镜、字幕及独立凭证"),
    "企业宣传": ("素材", "登记过的品牌、标志、产品画面、分镜及权利证明"),
}
示例 = "GitHub 开源项目解说 · Python Requests 如何把参数变成网址"


class 单次(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"参数重复 {option_string}")
        if self.nargs == 0:
            values = True
        elif not values or values != values.strip() or not values.isprintable():
            parser.error(f"{option_string} 不可为空、含首尾空白或控制符")
        setattr(namespace, self.dest, values)


def 解析(argv):
    p = argparse.ArgumentParser(
        prog="zsh 分类制作/统一入口/运行.command", allow_abbrev=False,
        description="本人私用非商业评估。省略 --预检 会交给原生产入口创建任务。",
        epilog=f"例：--主题 '{示例}' --预检。可用题目及别名见使用说明.md。")
    p.add_argument("--主题", required=True, action=单次, metavar="完整题目")
    p.add_argument("--类型", action=单次, metavar="类别", help="、".join(类别))
    g = p.add_mutually_exclusive_group()
    g.add_argument("--演练", nargs=0, action=单次, help="只用新三线各自的内部原创示例")
    g.add_argument("--清单", action=单次, metavar="相对路径", help="对应专题内的核权 JSON")
    p.add_argument("--预检", nargs=0, action=单次, help="只校验，不建任务、不渲染")
    if len(argv) > 1 and any(x in ("-h", "--help") for x in argv):
        p.error("帮助需单独使用")
    return p.parse_args(argv)


def 识别(a):
    if a.类型 is not None and a.类型.casefold() not in 别名:
        raise ValueError("类型不支持，可选 " + "、".join(类别))
    命中 = [名 for 名, 式 in 题式.items() if re.fullmatch(式, a.主题)]
    if len(命中) != 1:
        raise ValueError("主题未支持或有歧义，请单独使用说明中已核准的完整题目")
    名 = 命中[0]
    类, _ = 线路[名]
    if a.类型 is not None and 别名[a.类型.casefold()] != 类:
        raise ValueError(f"类型与主题冲突，此题属于{类}")
    if 名 not in 材料 and (a.演练 or a.清单):
        raise ValueError("月球、四季和 Requests 仅支持主题，不接受演练或清单")
    if 名 in 材料 and not (a.演练 or a.清单):
        raise ValueError(f"缺料，需要{材料[名][1]}。请提供 --清单，内部模拟须显式 --演练")
    return 名


def 普通文件(base, 名):
    # 先检查各原始路径分量，不能先 resolve 消去跳转或指向界内的链接。
    if not re.fullmatch(r"[^\\:\x00-\x1f]+", 名) or any(x in ("", ".", "..") for x in 名.split("/")):
        raise ValueError("只允许无跳转的相对路径")
    p = base
    for part in Path(名).parts:
        p = p / part
        try:
            s = p.lstat()
        except FileNotFoundError as e:
            raise ValueError(f"文件或上级目录不存在 {名}") from e
        if stat.S_ISLNK(s.st_mode):
            raise ValueError(f"禁止符号链接 {名}")
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or p.resolve(strict=True) != p:
        raise ValueError(f"须为无链接的普通文件 {名}")
    if not os.access(p, os.R_OK):
        raise ValueError(f"文件不可读 {名}")
    return p


def 查清单(名, 路):
    if len(路) > 180 or not 路.startswith(材料[名][0] + "/") or not 路.endswith(".json"):
        raise ValueError(f"清单只收专题目录内以 {材料[名][0]}/ 开头的相对 .json 路径")
    # 从项目根开始检查，连同专题目录本身。原样传给专题做内容和授权核验。
    p = 普通文件(项目, str(Path(线路[名][1]).parent) + "/" + 路)
    if not 0 < p.stat().st_size <= 1500000:
        raise ValueError("清单为空或过大")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def 入口(名):
    # 仅调用读过源码且登记了摘要的程序，绝不向未知生产入口试发探测参数。
    表 = json.loads(普通文件(本处, "协议摘要.json").read_text("utf-8"))[名]
    主 = 线路[名][1]
    文件 = 表["文件"]
    if 主 not in 文件 or not 文件:
        raise ValueError("生产入口未登记")
    for 路, 期望 in 文件.items():
        p = 普通文件(项目, 路)
        if hashlib.sha256(p.read_bytes()).hexdigest() != 期望:
            raise ValueError(f"已核验的协议或资料改变，请复核后更新摘要 {路}")
    启动 = ["/bin/zsh", "-f", str(项目 / 主)]
    if 名 not in 材料:
        return 启动, None
    专用 = str(Path(主).with_name("校验.command"))
    if os.path.lexists(项目 / 专用):
        if 专用 not in 文件:
            raise ValueError("独立校验入口尚未核实，停止调用")
        return 启动, ["/bin/zsh", "-f", str(项目 / 专用)]
    if 表.get("支持仅校验") is True:
        # 企业程序以追加模式打开原有空锁。锁丢失时不可让预检创建它。
        if 名 == "企业宣传":
            普通文件(项目, "分类制作/企业宣传/缓存/制作锁")
        return 启动, [*启动, "--仅校验"]
    raise ValueError(f"{名} 缺少已核实的校验.command 或 --仅校验，未启动生产")


def 调度(argv):
    a = 解析(argv)
    名 = 识别(a)
    主, 校 = 入口(名)
    参数 = ["--主题", a.主题]
    if a.演练:
        参数.append("--演练")
    if a.清单:
        原摘要 = 查清单(名, a.清单)
        参数.extend(["--清单", a.清单])
    if 校:
        结果 = subprocess.run([*校, *参数], env=环境, timeout=90)
        if 结果.returncode:
            print(f"{名} 核验未通过，未进入生产。退出码 {结果.returncode}", file=sys.stderr)
            return 结果.returncode if 结果.returncode > 0 else 128 - 结果.returncode
        if a.清单 and 查清单(名, a.清单) != 原摘要:
            raise ValueError("核验期间清单发生变化")
    if a.预检:
        范围 = "专题输入核验" if 校 else "仅核对已知题目、路由及协议资料摘要"
        类 = 线路[名][0]
        标题 = 类 if 类 == 名 else f"{类} · {名}"
        print(f"预检通过 · {标题} · {范围} · 未建任务、未渲染")
        print("生产入口", 线路[名][1], "参数", json.dumps(参数, ensure_ascii=False))
        return 0
    if 校 and 入口(名) != (主, 校):
        raise ValueError("核验期间入口改变")
    os.execve(主[0], [*主, *参数], 环境)


if __name__ == "__main__":
    try:
        sys.exit(调度(sys.argv[1:]))
    except subprocess.TimeoutExpired:
        print("专题核验超时，未进入生产。", file=sys.stderr)
        sys.exit(124)
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as e:
        print(f"调度失败 · {e}", file=sys.stderr)
        sys.exit(2)
