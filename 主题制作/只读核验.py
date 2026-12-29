"""只在独立的禁网、禁写进程中导入一路，避免两个专题中的“取证”等同名模块互串。"""
import json
from pathlib import Path
import re
import sys

根 = Path(__file__).resolve().parents[1]
项目 = {
    "Pillow": ("python-pillow/Pillow", "bdb90fd209a0e2cbbb82f55c7d2edcd22a68ccdc", "pad",
               "fcf6dd7d8cb9b2442790c763d03d32adcea98a273886da775b1d6f827d799d9e", "MIT-CMU"),
    "PyYAML": ("yaml/pyyaml", "a93e028b5f193cbd80e188f983fa2ff8d30c02f2", "safe_load",
               "fdaddcb548408e94b9cf428b429dc9b7f80638ae2cb286bbeb4f218246e06ad4", "MIT"),
}
基准 = {"Pillow": "快照2026122701184348334d37", "PyYAML": "快照2026122701180135665589"}


def 可比内容(数据):
    """仅排除采集时刻、页面响应摘要及大小。保留完整正文、路径、项目、模块清单和读取地址。"""
    def 访问项(x):
        if not re.fullmatch("[a-f0-9]{64}", x["响应摘要"]) or type(x["字节"]) is not int or x["字节"] <= 0:
            raise ValueError("采集记录缺失或不合规")
        return {k:v for k,v in x.items() if k not in ("时间", "响应摘要", "字节")}
    项 = {k:v for k,v in 数据["项目"].items() if k not in ("时间", "主页摘要")}
    表 = {p:{**v, "读取":访问项(v["读取"])} for p,v in 数据["文件"].items()}
    return json.dumps({**数据, "项目":项, "文件":表, "访问":[访问项(x) for x in 数据["访问"]]},
                      sort_keys=True, ensure_ascii=False, allow_nan=False)


def 限制(事件, 参数):
    if 事件.startswith(("socket.", "subprocess.", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.system")):
        raise PermissionError("离线检查禁止网络或启动其他程序")


def 行星(题):
    sys.path.insert(0, str(根 / "自主选题"))
    from 策划 import 选案, 编号
    from 取证 import 研究, 提取, 原件
    案 = 选案(题)  # 与生产入口相同，内部调用 选题.识别
    证 = 研究(案["星球"], 案["指标"], 提取(原件()))
    if 证["数据版本"] != "c7a6989c5f8e5cc498d77edc0cc35626641d4c7ae9bcc8d55881d22737c8eabc":
        raise ValueError("行星资料版本待复核")
    return dict(任务=编号(题), 来源=证["来源"], 快照=证["数据版本"], 星球=证["星球"],
                指标=证["指标"], 单位=证["单位"], 较大=证["较大"], 约倍数=证["约倍数"])


def 源码(名):
    sys.path.insert(0, str(根 / "开源研读/程序"))
    from 取证 import 载入
    from 解析 import 研读
    from 策划 import 方案
    from 公共 import 摘要
    仓, 提交, 入口, 初版, 许可 = 项目[名]
    基, 原 = 载入(仓, 提交, 基准[名])
    if 基.name != 基准[名] or 摘要(原) != 初版:
        raise ValueError("初版完整快照与登记摘要不符")
    快照, 数据 = 载入(仓, 提交)
    批次 = 摘要(数据)
    if not re.fullmatch("快照[0-9]{14}[a-f0-9]{8}", 快照.name) or 可比内容(原) != 可比内容(数据):
        raise ValueError("项目身份、文件、模块清单或来源地址与初版不符，停止")
    报 = 研读(数据, 入口)
    原报 = 研读(原, 入口)
    if (报["仓库"], 报["提交"], 报["路径"][0]["函数"], 报["快照摘要"], 报["许可"]) != (仓, 提交, 入口, 批次, 许可) or 报["路径"] != 原报["路径"]:
        raise ValueError("开源快照、入口或许可不符")
    案 = 方案(报)
    return dict(仓库=仓, 提交=提交, 入口=入口, 快照=快照.name, 快照摘要=批次, 许可=许可,
                基准快照=基.name, 基准摘要=初版, 文件数=len(数据["文件"]),
                标题=案["标题"], 镜头数=len(案["镜头"]), 调用=[x["调用"] for x in 报["路径"]])


if __name__ == "__main__":
    sys.addaudithook(限制)
    try:
        线路, 题目 = sys.argv[1:]
        print(json.dumps(行星(题目) if 线路 == "行星" else 源码(线路), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError, IndexError, ArithmeticError, ImportError) as e:
        print("离线核验未通过 ·", e, file=sys.stderr)
        sys.exit(2)
