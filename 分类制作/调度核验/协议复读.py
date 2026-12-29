"""在只读、断网的独立进程内调用旧源码的纯选题和资料核对函数。"""
import json
import os
from pathlib import Path
import sys

if os.getenv("专题只读比对") != "启用":
    sys.exit("只允许由复测启动")
根 = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(根/"分类制作/统一入口"), str(根/"代码库"), str(根/"跨主题验证/候选程序")]
from 生产角色 import 总导演, 研究员
from 核验 import 路由, 研究
from 调度 import 识别, 解析

def 断言(条件, 题):
    if not 条件:
        raise ValueError(题)

def 校对(名, 题):
    断言(识别(解析(["--主题", 题])) == 名, 题)
    if 名 == "月球":
        选 = 总导演({}, None, {"主题": 题, "用途": "本人私用非商业评估"})
        断言(选["原题"] == 题 and 选["类型"] == "科学科普", 题)
        断言(研究员({"选题": 选}, None, {})["主题"] == 题, 题)
    else:
        选 = 路由(题)
        断言(选["原题"] == 题 and 选["包"] == ("四季科普" if 名 == "四季" else "开源项目"), 题)
        if 名 == "四季":
            断言(选["参数"] is None or 25 <= 选["参数"] <= 55, 题)
        if 题 in ("为什么会有四季","GitHub 开源项目解说 · Python Requests 如何把参数变成网址","Requests 同名标签 示例=hot tea","北纬35度的春分昼长"):
            结果 = 研究(选)["实验"]
            if 名 == "Requests":
                断言(结果["已发送"] is False and 结果["输入"] == 选["参数"], 题)
            else:
                断言(结果["纬度"] == (选["参数"] or 40), 题)
    return 题

题表 = {
    "月球": ["月球也会自转吗？", "月球也会自转吗", "月球会自转吗", "月球为什么总是同一面朝向地球", "月相周期为什么比公转长", "月球同步自转"],
    "四季": ["为什么会有四季", "四季是怎么形成的", "地轴倾角与四季", "北纬35度的春分昼长", "南纬25度的四季", "北纬55度的四季"],
    "Requests": ["GitHub 开源项目解说 · Python Requests 如何把参数变成网址","Python Requests参数", "Python Requests如何把参数变成网址",
                 "Python Requests 参数", "requests 请求准备", "Requests 同名标签 示例=hot tea", "Requests 查询参数", "Requests 参数", "Requests"],
}
for 名, 题组 in 题表.items():
    for 题 in 题组:
        校对(名, 题)
for 题 in ["Requests库URL参数", "四季与Requests", "为什么有四季和月球"]:
    try:
        路由(题)
    except ValueError:
        continue
    sys.exit("上游已改变，应重审拒绝样例 " + 题)
print(json.dumps(题表, ensure_ascii=False))
