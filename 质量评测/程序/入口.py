"""终端的标准输出仅含一个 JSON，过程与人工提示走标准错误。"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from 边界 import 区, 需, 基线, 模拟, 验路, 本区
from 流程 import 执行批, 核查, 禁止, 恢复


def 专题(s):
    for k, b in 基线.items():
        if s in (k, b["目录"].split("/")[-1], b["目录"].split("/")[-1][2:10]) or (k == "开源解说" and s == "Requests"):
            return k
    raise ValueError("仅接受六条指定原片、任务全号或指定八位前缀")


def main():
    parser = argparse.ArgumentParser(description="七维独立评测，仅本人私用。标准输出为 JSON。")
    sub = parser.add_subparsers(dest="命令", required=True)
    for name, desc in (("复测","逐片核对原任务并完整复测"), ("演练","真实降响、模拟84分和一次修复"),
                       ("轻声演练","规格内降响，模拟明确要求调音"),
                       ("核准","本人交互确认已填写的独立评价，重新复测")):
        p = sub.add_parser(name, help=desc)
        if name == "核准":
            p.add_argument("专题")
            p.add_argument("批次")
        else:
            p.add_argument("专题", nargs="?", default="全部" if name == "复测" else "开源解说")
    for n in ("核查","核查演练"):
        sub.add_parser(n, help="只读复查封存记录和原件").add_argument("批次")
    sub.add_parser("恢复", help="仅另开批次补跑中断或失败的原件复测").add_argument("批次")
    sub.add_parser("自测", help="隔离运行反例和边界测试")
    a = parser.parse_args()
    需(模拟 == (a.命令 in ("演练", "轻声演练", "自测", "核查演练")), "命令域错误")
    lock = 区/"工作锁"
    if not os.path.lexists(lock):
        lock.open("xb").close()
    with 验路(lock).open("rb") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.命令.startswith("核查"):
            return 核查(a.批次), 0
        if a.命令 == "恢复":
            return 恢复(a.批次)
        if a.命令 == "自测":
            from 反例 import 自测
            return 自测()
        names = list(基线) if a.命令 == "复测" and a.专题 == "全部" else [专题(a.专题)]
        return 执行批(a.命令, names, getattr(a, "批次", None))


if __name__ == "__main__":
    try:
        result, code = main()
    except (Exception, KeyboardInterrupt) as e:
        result, code = {"状态":"阻断待复核", "模拟":模拟, "达标":False, "人工总分":None,
                        "故障":type(e).__name__+" "+str(e)[:900], **禁止}, 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    sys.exit(code)
