"""离线重建，源目录固定。无参数创建新快照，--核对 选定快照复验。"""
import argparse
import json
import os
import re
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from 核对 import 项目, 本库, 受控, 任务式, 证据, 摘要, 指纹, 要求, 读
from 人工评价 import 归类

规则版本 = "1.0.0"
分组 = ("真实失败", "技术通过待人工", "优秀", "人工已评未列优秀", "隔离待查")
快照式 = re.compile(r"版本\d{8}日\d{6}时[0-9a-f]{12}")

def 扫描(来源, 库):
    受控(来源, True)
    受控(库, True)
    结果 = {名: [] for 名 in 分组}
    for d in sorted(来源.iterdir()):
        if not 任务式.fullmatch(d.name):
            continue
        try:
            项 = 归类(证据(d), 库)
        except (ValueError, TypeError, OSError, KeyError, IndexError, AttributeError, StopIteration,
                sqlite3.Error, RecursionError, OverflowError, RuntimeError) as e:
            原因 = "任务锁被占用，跳过" if isinstance(e, BlockingIOError) else type(e).__name__ + " " + str(e)[:220]
            项 = {"任务":d.name, "分类":"隔离待查", "原因":原因}
        结果[项["分类"]].append(项)
    return 结果

def 生成文件(结果):
    统计 = {k:len(v) for k,v in 结果.items()}
    文 = ["# 生产案例索引", "", "仅供本人私用非商业评估 · 候选经验不会自动改写技能。", "",
         "按任务编号排列。带有演练中断记录的任务按最终质检、复盘及交付共同判断。", "",
         "|分类|任务数|", "|---|---:|"]
    经验 = []
    文件 = {}
    for 组, 列 in 结果.items():
        文.append(f"|[{组}](./{组}.json)|{len(列)}|")
        文件[组 + ".json"] = 列
    文.extend(["", "[候选经验](./候选经验.json) · [版本及校验摘要](./版本.json)", ""])
    for 组, 列 in 结果.items():
        文.extend(["## " + 组, ""])
        if not 列:
            文.extend(["暂无符合条件的记录。", ""])
        for j in 列:
            号 = j["任务"]
            if 组 == "隔离待查":
                文.extend([f"- {号}　{j['原因']}", ""])
                continue
            路 = "../../../产出视频/" + 号 + "/"
            题 = j["主题"].replace("\n"," ").replace("<","＜").replace("[","［")
            评 = j["人工评价"]
            人 = str(评["书面评价"]["总分"]) + " 分" if 评 else "无已核准人工评价"
            文.extend([f"### {题} · {j['秒数']} 秒 · {j['帧数']} 帧", "",
                      f"任务 `{号}`  ", f"生产版本 `{j['生产版本']}`  ",
                      f"已核 {j['已核文件数']} 个登记文件。{人}。", "",
                      f"[原片]({路}{j['成片']}) · [质检]({路}{j['质检']}) · [终态证据]({路}{j['终态证据']}) · [候选原件]({路}{j['候选来源']})", ""])
            if j["问题"]:
                文.append("未通过项目为" + "、".join(j["问题"]) + "。")
                for 键,值 in j["冻结日志秒"]:
                    if 键 == "duration":
                        文.append(f"完整解码记录检出 {值} 秒定格。")
                文.append("")
            for 建议 in j["候选经验"]:
                经验.append({k:j[k] for k in ("任务","分类","生产版本","成片摘要","候选来源","候选摘要","问题")}
                          | {"建议":建议, "状态":"待对照验证，未启用", "稳定技能自动更新":False})
                文.append("- 候选建议　" + 建议)
            文.append("")
    文件["候选经验.json"] = 经验
    return {k:json.dumps(v, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
            for k,v in 文件.items()} | {"索引.md":"\n".join(文) + "\n"}, 统计

def 运行版本():
    return {名:指纹(本库/名) for 名 in ("重建.py","核对.py","人工评价.py")}

def 核验快照(目录, 结果=None):
    受控(目录, True)
    要求(快照式.fullmatch(目录.name), "快照名称非法")
    版 = 读(目录 / "版本.json")
    要求(版["版本号"] == 目录.name, "快照编号不符")
    文件名 = {k + ".json" for k in 分组} | {"候选经验.json", "索引.md"}
    要求(set(版["文件摘要"]) == 文件名, "快照缺项")
    for 名 in sorted(文件名):
        要求(指纹(目录 / 名) == 版["文件摘要"][名], "快照内容不符 " + 名)
    内容 = {k:读(目录 / (k + ".json")) for k in 分组}
    要求(摘要(内容) == 版["内容摘要"] and 版["统计"] == {k:len(v) for k,v in 内容.items()}, "快照统计不符")
    if 结果 is not None:
        要求(摘要(结果) == 版["内容摘要"], "现有任务与该快照不一致，按需生成新版")
        文件, _ = 生成文件(结果)
        要求(all((目录 / k).read_text(encoding="utf-8") == v for k,v in 文件.items()), "派生索引与源不符")
    return 版

def 保存(结果, 库):
    文件, 统计 = 生成文件(结果)
    时间 = datetime.now().astimezone()
    号 = 时间.strftime("版本%Y%m%d日%H%M%S时") + uuid.uuid4().hex[:12]
    根 = 受控(库, True) / "历史版本"
    根.mkdir(exist_ok=True)
    目录 = 受控(根, True) / 号
    目录.mkdir(exist_ok=False)
    for 名, 文 in 文件.items():
        with (目录 / 名).open("x", encoding="utf-8") as f:
            f.write(文)
    版本 = {"版本号":号, "生成时间":时间.isoformat(), "规则版本":规则版本, "程序摘要":运行版本(),
          "统计":统计, "内容摘要":摘要(结果), "文件摘要":{名:指纹(目录 / 名) for 名 in 文件},
          "证据范围":"产出视频的直接任务目录及独立本机人工核准记录", "自动启用候选":False}
    # 完成标志最后写入。重建使用不同目录，绝不覆盖旧快照或未完成目录。
    with (目录 / "版本.json").open("x", encoding="utf-8") as f:
        json.dump(版本, f, ensure_ascii=False, indent=2)
    核验快照(目录, 结果)
    return 目录

def 主程序():
    命令 = argparse.ArgumentParser(description="只读核对生产任务，不发起渲染。")
    命令.add_argument("--核对", metavar="版本目录名", help="与本机原件逐项复核，不写入新快照")
    参数 = 命令.parse_args()
    要求(本库 == Path("/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/知识库"), "工作区不符")
    结果 = 扫描(项目 / "产出视频", 本库)
    if 参数.核对:
        要求(快照式.fullmatch(参数.核对), "只能指定原快照目录名")
        目录 = 本库 / "历史版本" / 参数.核对
        核验快照(目录, 结果)
        print("历史版本与现有任务复核一致")
    else:
        目录 = 保存(结果, 本库)
    print(目录 / "索引.md")
    print("　".join(f"{k} {len(v)}" for k,v in 结果.items()))
    print("内容摘要", 摘要(结果))
    if 结果["隔离待查"] or not any(结果.values()):
        raise SystemExit(2)

if __name__ == "__main__":
    主程序()
