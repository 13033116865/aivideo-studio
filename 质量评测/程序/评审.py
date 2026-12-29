"""本人独立审片与规则判定。模拟数据的协议域、核准语和输出字段均不同。"""
from datetime import datetime
import json
import sys
import select
from 边界 import 权重, 需, 读, 指纹, 写, 时间, 模拟
from 媒体 import 可校正
from 原件 import 通用

真声明 = "我已完整观看并听审本片，以上为本人真实评价"
模拟声明 = "仅模拟门槛测试，没有进行人工审片"
职责 = {
    "叙事与脚本": ("编剧", "按原评语核对开场问题、因果关系和结尾回应，修改脚本后重做受影响镜头。"),
    "视觉表现": ("视觉设计师", "复查主体遮挡、标注对比和安全边距，重做问题画面。"),
    "镜头和剪辑": ("视频剪辑师", "逐帧检查切点、冻结、补镜进出边界，重导受影响片段。"),
    "信息准确性": ("研究员", "回查原始出处、数字及实验结果，更正口播与字幕后复核。"),
    "旁白和音频": ("音频导演", "复听发音、停顿、动态与底噪，重混后复测响度、真峰及旁白对齐。"),
    "字幕和排版": ("视频剪辑师", "逐句对照口播和时码，修正字距、错字、遮挡与行宽。"),
    "整体节奏": ("分镜导演", "按镜核对信息密度和停留时间，重新安排转场、停顿与旁白。")
}


def 绑定(证, 片, 批号, 演练):
    return {"类型": "模拟人评·永不入正式库" if 演练 else "本人独立审片",
            "批次": 批号, "任务": 证["任务"], "生产版本": 证["生产版本"],
            "原片摘要": 证["原片摘要"], "成片": 片["成片"], "成片摘要": 片["成片摘要"]}


def 空表(身份):
    return {**身份, "审片人": "", "审片时间": "", "实看全片": False, "实听全片": False, "独立打分": False,
            "声明": "", "分项": {k: {"分数": None, "原因": ""} for k in 权重},
            "总分": None, "结论": "", "音频诉求": "无"}


def 有文字(v):
    return type(v) is str and 0 < len(v) <= 600 and v == v.strip() and v.isprintable() and v not in (
        "无", "待填", "略", "未知", "待定", "未审", "未填写", "无意见", "-", "N/A")


def 验评(a, 身份, 演练, 最早=None):
    需(身份["类型"] == ("模拟人评·永不入正式库" if 演练 else "本人独立审片")
      and a.keys() == 空表(身份).keys() and all(a[k] == v for k,v in 身份.items()), "评分域、版本、批次或成片指纹不符")
    需(a["声明"] == (模拟声明 if 演练 else 真声明) and 有文字(a["审片人"]) and
      all(a[k] is True for k in ("实看全片","实听全片","独立打分")), "缺独立审片或实看实听确认")
    t = datetime.fromisoformat(a["审片时间"])
    需(t.utcoffset() is not None and t <= datetime.now().astimezone() and
      (not 最早 or t >= datetime.fromisoformat(最早)), "时间须带时区，在出表后且不晚于当前")
    需(type(a["分项"]) is dict and list(a["分项"]) == list(权重), "七维缺失或顺序不符")
    for k, m in 权重.items():
        v = a["分项"][k]
        需(type(v) is dict and v.keys() == {"分数", "原因"} and type(v["分数"]) is int and
          0 <= v["分数"] <= m and 有文字(v["原因"]), k+"缺少有效分数或原因")
    需(type(a["总分"]) is int and sum(v["分数"] for v in a["分项"].values()) == a["总分"], "总分求和不符")
    需(a["结论"] in ("需返工", "达标", "优秀") and (a["总分"] >= 85 or a["结论"] == "需返工"), "未到85分必须返工")
    需(a["音频诉求"] in ("无", "旁白偏轻") and (a["音频诉求"] == "无" or
      (a["分项"]["旁白和音频"]["分数"] < 10 and a["结论"] == "需返工")), "音频诉求与分项或结论冲突")
    if not 演练:
        需("模拟" not in a["审片人"] and not any(v["原因"].startswith(("模拟边界验证","模拟反馈")) for v in a["分项"].values()), "拒绝模拟人评")
    return a


def 核准(p, 身份, 最早, d, 账):
    需(not 模拟 and sys.stdin.isatty() and sys.stderr.isatty(), "真实评价只能由本人在交互终端确认")
    码 = 指纹(p, 65536)
    a = 验评(读(p, 65536), 身份, False, 最早)
    print(json.dumps(a, ensure_ascii=False, indent=2), file=sys.stderr)
    print("不授权发布。请输入审片人标识，再在下一行输入完整声明和空格及成片摘要末八位。", file=sys.stderr)
    for 预期 in (a["审片人"], 真声明 + " " + 身份["成片摘要"][-8:]):
        需(select.select([sys.stdin], [], [], 账.检查())[0], "确认超时")
        需(sys.stdin.readline(1024).strip() == 预期, "本人未核准")
    需(指纹(p) == 码 and 读(p) == a, "确认期间原稿发生变化")
    写(d/"本人评价.json", a)
    写(d/"核准回执.json", {**身份, "本人确认": 真声明, "审片人": a["审片人"], "时间": 时间(),
                       "原稿摘要": 码, "评价摘要": 指纹(d/"本人评价.json")})
    return a


def 处理意见(q, a):
    返 = a is not None and (a["总分"] < 85 or a["结论"] == "需返工")
    工单 = []
    if 返:
        for k,m in 权重.items():
            v = a["分项"][k]
            if v["分数"] < m:
                人, 建议 = 职责[k]
                工单.append({"维度": k, "扣分": m-v["分数"], "原因": v["原因"], "责任角色": 人, "修改建议": 建议})
        工单.sort(key=lambda x: -x["扣分"])
        if not 工单:
            工单.append({"责任角色": "总导演", "修改建议": "本人要求返工，请复核各维意见和满分结论。"})
    for 失败 in q["未通过"]:
        k = "旁白和音频" if 失败 in ("静音","响度","真峰","旁白对齐","采样数与画面一致") else (
            "字幕和排版" if "字幕" in 失败 else "镜头和剪辑")
        工单.append({"技术项": 失败, "责任角色": 职责[k][0], "修改建议": 职责[k][1]})
    return 工单


def 判定(q, a, 已返工=False):
    """仅接收已核权、原质检完整且通过、已复测的对象。技术不合格时任何评分均不能通过。"""
    需(通用 <= q["检查"].keys() and q["通过"] is all(q["检查"].values()) and q["未通过"] == [k for k,v in q["检查"].items() if not v]
      and all(type(v) is bool for v in q["检查"].values()), "复测结论冲突")
    if a is not None:
        需(a["成片摘要"] == q["成片摘要"] and a["成片"] == q["成片"], "成片变更，旧分失效")
    工单 = 处理意见(q, a)
    目标 = None if 已返工 else 可校正(q, a is not None and a["音频诉求"] == "旁白偏轻")
    if 工单:
        状态 = "进入自动返工" if 目标 else ("技术未通过待复核" if not q["通过"] else "人工要求返工待复核")
    elif a is None:
        状态 = "技术通过待人工"
    elif a["类型"] == "模拟人评·永不入正式库":
        状态 = "模拟过线"
    else:
        状态 = "本人核准优秀" if a["结论"] == "优秀" else "本人核准达标"
    return {"状态": 状态, "达标": 状态 in ("本人核准优秀","本人核准达标"), "目标LUFS": 目标, "返工单": 工单}
