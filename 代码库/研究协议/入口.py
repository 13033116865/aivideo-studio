"""代码库/研究协议 的命令行入口。仅限本人本机非商业私用。"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from 协议 import (研究, 就绪, 编号, 默认任务根, 核路径, 需, 归档, 此刻,
                  证据核验级别, 模型, 服务, 指纹, 读取)


def 运行():
    p = argparse.ArgumentParser(description="任意主题自主研究的结构化输出协议，仅本机私用。", allow_abbrev=False)
    p.add_argument("--主题", metavar="中文题目")
    p.add_argument("--恢复", metavar="任务编号")
    p.add_argument("--自检", action="store_true", help="运行离线单元测试，不调用模型")
    a = p.parse_args()
    if a.自检:
        import 测试
        sys.exit(测试.主())
    需(sum(x is not None for x in (a.主题, a.恢复)) == 1, "须指定唯一主题或恢复编号")
    核路径(默认任务根, Path(__file__).resolve().parent.parent.parent)
    默认任务根.mkdir(parents=True, exist_ok=True)
    if a.恢复 is not None:
        需(re.fullmatch(r"任务[0-9a-f]{16}", a.恢复), "任务编号格式错误")
        目录 = 默认任务根 / a.恢复
        核路径(目录, 默认任务根)
        主题 = json.loads(读取(目录 / "选题.json", 默认任务根))["主题"]
        需(a.恢复 == 编号(主题), "任务编号与主题不符")
    else:
        主题 = a.主题.strip(" 　")
        目录 = 默认任务根 / 编号(主题)
        核路径(目录, 默认任务根)
    print("处理", 目录.name, flush=True)
    try:
        就绪()
    except ValueError as 错:
        目录.mkdir(exist_ok=True)
        归档(目录 / "跳过.json", dict(时间=此刻(), 模型=模型, 服务=服务,
                                      原因=str(错), 说明="未启动、未下载、未改动模型服务"), 默认任务根)
        print(json.dumps(dict(任务=目录.name, 跳过=True, 原因=str(错)), ensure_ascii=False), flush=True)
        return
    try:
        _, 验 = 研究(主题, 目录=目录)
    except ValueError as 错:
        sys.exit("停止，" + str(错))
    print(json.dumps(dict(任务=目录.name, 研究资料="研究资料.json",
                          摘要=指纹(读取(目录 / "研究资料.json", 默认任务根)),
                          请求次数=验["请求次数"], 解析方式=验["解析方式"],
                          证据核验级别=证据核验级别, 联网核验=False), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    try:
        运行()
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as 错:
        sys.exit("停止，" + (str(错) if type(错) is ValueError else "文件、接口或证据异常 " + type(错).__name__))
