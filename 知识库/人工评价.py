"""本机本人手工审片后，才可在终端确认一份书面评价。重建索引从不执行核准。"""
import json
import os
import re
import sys
from datetime import datetime
from 核对 import 项目, 本库, 要求, 受控, 任务式, 读, 指纹, 证据

权重 = dict(zip("叙事与脚本 视觉表现 镜头和剪辑 信息准确性 旁白和音频 字幕和排版 整体节奏".split(),
               (20,20,15,15,10,10,10)))
确认 = "我已完整观看并听审本片，以上为本人真实评价"

def 验评(评, 项):
    要求(项["分类"] == "技术通过待人工", "仅可审核技术通过的原片")
    for 键 in ("任务", "成片摘要", "生产版本"):
        要求(评[键] == 项[键], "人工评价未对应同一任务、版本和成片")
    要求(评["声明"] == 确认 and isinstance(评["审片人"], str) and 评["审片人"].strip()
       and isinstance(评["评语"], str) and 评["评语"].strip(), "缺少人工听审声明、审片人或评语")
    时间 = datetime.fromisoformat(评["审片时间"])
    要求(时间.utcoffset() is not None and 时间 <= datetime.now().astimezone(), "审片时间需带时区且不能在未来")
    分 = 评["分项"]
    要求(分.keys() == 权重.keys() and all(type(分[k]) is int and 0 <= 分[k] <= m for k,m in 权重.items()), "七维分数或范围有误")
    要求(type(评["总分"]) is int and sum(分.values()) == 评["总分"], "人工总分不符")
    要求(评["结论"] in ("优秀", "未列优秀") and (评["结论"] != "优秀" or 评["总分"] >= 85), "优秀需人工明确认可且至少 85 分")
    return 时间

def 归类(项, 库=本库):
    if 项["分类"] != "技术通过待人工":
        return 项
    号 = 项["任务"]
    目录 = 库 / "人工核准"
    if not os.path.lexists(目录):
        return 项
    回执 = []
    for p in 受控(目录, True).iterdir():
        if not re.fullmatch(号 + "核准[0-9a-f]{64}\\.json", p.name):
            continue
        凭 = 读(p)
        码 = 凭["评价摘要"]
        要求(re.fullmatch("[0-9a-f]{64}", 码) and p.name == 号 + "核准" + 码 + ".json", "回执不符")
        评档 = 受控(库 / "人工原件", True) / (号 + "评价" + 码 + ".json")
        要求(指纹(评档) == 码, "人工评价原件变动")
        评 = 读(评档)
        时间 = 验评(评, 项)
        核准时间 = datetime.fromisoformat(凭["核准时间"])
        要求(凭["本人确认"] == 确认 and 凭["审片人"] == 评["审片人"] and 凭["任务"] == 号
           and 凭["成片摘要"] == 项["成片摘要"] and 时间 <= 核准时间 <= datetime.now().astimezone(), "人工核准记录不匹配")
        回执.append((核准时间, 码, 评, 指纹(p)))
    if not 回执:
        return 项
    _, 码, 评, 凭码 = max(回执)
    return {**项, "分类": "优秀" if 评["结论"] == "优秀" else "人工已评未列优秀",
            "人工评价": {"书面评价":评, "评价摘要":码, "核准摘要":凭码, "核准次数":len(回执)}}

def 核准(号):
    要求(sys.stdin.isatty() and sys.stdout.isatty(), "仅限本人在交互终端核准")
    要求(任务式.fullmatch(号), "无效任务号")
    项 = 证据(项目 / "产出视频" / 号)
    原稿 = 受控(本库 / "待审材料", True) / (号 + ".json")
    评 = 读(原稿)
    验评(评, 项)
    摘 = 指纹(原稿)
    print("请确认下列内容来自本人全片听审。核准不授予任何发布权。")
    print(json.dumps(评, ensure_ascii=False, indent=2))
    要求(input("请亲自输入审片人标识：").strip() == 评["审片人"], "身份不一致")
    要求(input("键入「" + 确认 + "」确认：").strip() == 确认, "未确认")
    要求(指纹(原稿) == 摘 and 读(原稿) == 评, "确认期间评价内容改变")
    for 名 in ("人工原件", "人工核准"):
        (本库 / 名).mkdir(exist_ok=True)
        受控(本库 / 名, True)
    原件 = 本库 / "人工原件" / (号 + "评价" + 摘 + ".json")
    if not os.path.lexists(原件):
        with 原件.open("xb") as f:
            f.write(原稿.read_bytes())
    要求(指纹(原件) == 摘, "人工原件异常")
    凭 = {"任务":号, "审片人":评["审片人"], "成片摘要":项["成片摘要"], "本人确认":确认,
         "核准时间":datetime.now().astimezone().isoformat(), "评价摘要":摘}
    with (本库 / "人工核准" / (号 + "核准" + 摘 + ".json")).open("x", encoding="utf-8") as f:
        json.dump(凭, f, ensure_ascii=False, indent=2)
    print("已追加人工评价及核准回执。重建索引后生效。")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法：python3 -B 知识库/人工评价.py 任务编号")
    核准(sys.argv[1])
