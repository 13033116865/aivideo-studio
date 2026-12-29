"""每次新批次。先过硬门槛，再按独立人评判定。已消费的真实返工不可在重启后重置。"""
import os
import re
import sys
import uuid
from datetime import datetime
from 边界 import (本区, 区, 程序, 模拟, 项目, 用途, 限制, 权重, 需, 基线, 时间, 读, 写, 新建,
                指纹, 验路, 文件表, 预算, 容量)
from 原件 import 原件
from 媒体 import 媒体
from 评审 import 绑定, 空表, 核准, 判定
from 核对 import 摘要

if 模拟:
    sys.path.insert(0, str(验路(本区/"测试", True)))
    from 模拟 import 造例

版本 = 摘要({p.name: 指纹(p) for p in [本区/"运行.command", *程序.glob("*.py"), 程序/"原件基线.json"]})
禁止 = {"发布": False, "自动发布": False, "商用": False, "外发": False, "允许写知识库": False,
      "稳定技能自动更新": False, "外部费用元": 0}


def 取批(编号):
    需(re.fullmatch(r"批次[0-9]{14}[a-f0-9]{12}", 编号), "批次编号错误")
    return 验路(区 / 编号, True)


def 清册(d):
    return {str(f.relative_to(d)): 指纹(f) for f in 文件表(d) if f not in (d/"封存.json", d/"本人填写.json")}


def 查封(d):
    r = 读(d/"封存.json")
    需(r["模拟"] is 模拟 and r["文件"] == 清册(d) and r["批次"] == d.parent.name, "记录缺失、被改动或混用演练")
    x = 读(d/"结果.json")
    需(x["模拟"] is 模拟 and x["批次"] == d.parent.name and x["专题"] == d.name and
      x["用途"] == 用途 and all(x[k] == v for k,v in 禁止.items()), "记录归属或使用范围冲突")
    return x


def 读前次(前, k, 证):
    需(not 模拟, "禁止用模拟记录核准")
    p = 取批(前)/k
    x = 查封(p)
    汇 = 读(p.parent/"汇总.json")
    需(汇["模拟"] is False and 汇["批次"] == 前 and 汇["评测版本"] == 版本 and
      [条["封存摘要"] for 条 in 汇["条目"] if 条["专题"] == k] == [指纹(p/"封存.json")], "前次批次封存不一致")
    需(x["评测版本"] == 版本 and x["状态"] == "技术通过待人工" and x["原证据"] == 证
      and x["人工总分"] is None and x["技术通过"] is True, "前次评测不可用于核准")
    片 = 项目 / x["成片"]
    需(片 == (p/"校正版.mp4" if x["已返工"] else 项目/证["原片"]) and 指纹(片) == x["成片摘要"], "前次成片变更")
    需(读(p/"空白审片单.json") == 空表(绑定(证, x, 前, False)), "审片单绑定错误")
    return p, x, 片


def 要求额度(d, 证, q):
    if 模拟:
        return
    p = 区 / ("已用返工" + 证["原片摘要"] + ".json")
    需(not os.path.lexists(p), "此原片一次自动返工额度已使用，停止待复核")
    写(p, {"批次": d.parent.name, "专题": d.name, "输入摘要": q["成片摘要"], "开始": 时间()})


def 片段(q):
    return {k: q[k] for k in ("成片", "成片摘要", "帧数", "秒数", "音轨采样数", "音画差秒", "包络相关",
             "媒体统计", "视频包与时码摘要", "证据目录", "检查", "未通过")}


def 操作(d, k, 账, 前, 工具, 轻声):
    with 原件(k, 账) as 输入:
        证, 片, _, _ = 输入
        写(d/"原件核对.json", 证)
        m = 媒体(账, 输入, 工具)
        a, 已返工, 对比 = None, False, None
        if 前:
            p, x, 片 = 读前次(前, k, 证)
            已返工 = x["已返工"]
            a = 核准(p/"本人填写.json", 绑定(证, x, 前, False), x["出表时间"], d, 账)
        q = m.复测(片, "原件复测" if not 已返工 else "前版复测")
        if 前:
            需(q["成片摘要"] == x["成片摘要"] and 查封(p) == x, "复核期间证据发生变动")
        if 模拟:
            需(q["通过"], "演练必须以复测通过的原片为起点")
            q = m.复测(m.降响(q, 轻声), "缺陷复测")
            if 轻声:
                需(q["通过"] and -22 <= q["媒体统计"]["综合响度"] <= -19, "轻声副本未在预期范围")
            else:
                需(q["未通过"] == ["响度"] and q["媒体统计"]["综合响度"] < -22, "未得到预期单一缺陷")
            a = 造例(绑定(证, q, d.parent.name, True))
            写(d/"模拟人评永不入库.json", a)
        初判 = 判定(q, a, 已返工)
        写(d/"初判.json", {"模拟": 模拟, "输入": 片段(q), **初判})
        决 = 初判
        if 初判["目标LUFS"] is not None:
            要求额度(d, 证, q)
            后 = m.校正(q, 初判["目标LUFS"], a is not None and a["音频诉求"] == "旁白偏轻")
            需(后["成片摘要"] != q["成片摘要"], "无新版本")
            对比 = 读(d/"返工对比.json")
            q, a, 已返工 = 后, None, True
            决 = 判定(q, None, 已返工=True)
        需(指纹(项目/q["成片"]) == q["成片摘要"], "交付前媒体变更")
        if 模拟:
            需(已返工 and not 决["达标"] and a is None and 决["状态"] == "技术通过待人工", "演练新版本流转异常")
        elif 决["状态"] == "技术通过待人工":
            写(d/"空白审片单.json", 空表(绑定(证, q, d.parent.name, False)))
        结果 = {**决, **片段(q), "原证据": 证, "技术通过": q["通过"], "已返工": 已返工,
              "返工对比": 对比, "返工前意见": 初判["返工单"] if 对比 else [],
              "人工总分": a["总分"] if a else None, "人工评价": a,
              "出表时间": 时间() if (d/"空白审片单.json").exists() else None,
              "下一步": ("停止并交责任角色复核" if 决["返工单"] else
                 "隔离测试结束，禁止作为人评" if 模拟 else "仅保留本机记录" if a else "本人逐片完整审看听审并独立打分")}
    账.检查()
    return 结果


def 一片(批, k, 前=None, 轻声=False):
    d = 新建(批/k)
    基本 = {"协议": 1, "评测版本": 版本, "批次": 批.name, "专题": k, "模拟": 模拟, "依据批次": 前,
          "用途": 用途, "权重": 权重, "最低分": 85, **禁止, "开始": 时间()}
    账, 工具 = 预算(d), []
    写(d/"启动.json", {**基本, "上限": 限制})
    try:
        x = 操作(d, k, 账, 前, 工具, 轻声)
    except (Exception, KeyboardInterrupt) as e:
        x = {"状态": "阻断待复核", "达标": False, "技术通过": False, "人工总分": None, "人工评价": None,
             "故障": type(e).__name__ + " " + str(e)[:900],
             "返工单": [{"责任角色": "质量评估师" if not 账.返工 else "音频导演",
                       "修改建议": "先核对原件、授权、输入及工具记录。保留失败文件，禁止直接复用未封存片。"}],
             "下一步": "用核查命令定位。只读复测可另开批次，已扣返工次数不重置。"}
        写(d/"失败.json", x)
    写(d/"工具记录.json", 工具)
    r = {**基本, **x, "结束": 时间(), "预算": 账.统计()}
    写(d/"结果.json", r)
    写(d/"封存.json", {"批次": 批.name, "模拟": 模拟, "文件": 清册(d)})
    return r


def 新批(命令, 专题, 前=None, 恢复自=None):
    需(容量(区) + len(专题)*限制["单次任务写入字节"] <= 限制["单区字节"], "区域剩余配额不足，未启动")
    批 = 新建(区 / ("批次"+datetime.now().strftime("%Y%m%d%H%M%S")+uuid.uuid4().hex[:12]))
    写(批/"计划.json", {"命令": 命令, "恢复自": 恢复自, "评测版本": 版本, "专题": 专题, "模拟": 模拟, "依据批次": 前,
                    "上限": 限制, "开始": 时间()})
    print("批次目录", 批, file=sys.stderr, flush=True)
    return 批


def 执行批(命令, 专题, 前=None, 恢复自=None):
    需(模拟 == (命令 in ("演练","轻声演练")) and (命令 == "核准") == bool(前), "命令与记录域不匹配")
    批 = 新批(命令, 专题, 前, 恢复自)
    条目 = []
    for k in 专题:
        x = 一片(批, k, 前, 命令 == "轻声演练")
        t = {n: x.get(n) for n in ("专题", "状态", "技术通过", "达标", "人工总分", "成片", "成片摘要", "故障")}
        t.update(结果=str((批/k/"结果.json").relative_to(项目)), 封存摘要=指纹(批/k/"封存.json"))
        条目.append(t)
        print(k, x["状态"], x.get("故障",""), file=sys.stderr, flush=True)
    r = {"批次": 批.name, "评测版本": 版本, "模拟": 模拟, "计划摘要": 指纹(批/"计划.json"),
         "条目": 条目, "可作为真实人评": False if 模拟 else any(t["人工总分"] is not None for t in 条目), **禁止}
    写(批/"汇总.json", r)
    return r, 0 if all(t["状态"] == "技术通过待人工" or t["达标"] for t in 条目) else 2


def 核查(编号):
    d = 取批(编号)
    r, 计划 = 读(d/"汇总.json"), 读(d/"计划.json")
    需(all(r[n] == v for n,v in 禁止.items()) and 计划["模拟"] is 模拟 and
      r["可作为真实人评"] is (not 模拟 and any(t["人工总分"] is not None for t in r["条目"])), "汇总权限或评分域异常")
    需(r["批次"] == 编号 and r["模拟"] is 模拟 and r["计划摘要"] == 指纹(d/"计划.json")
      and 计划["专题"] == [v["专题"] for v in r["条目"]] and 计划["评测版本"] == 版本 == r["评测版本"], "汇总、版本或批次不符")
    for v in r["条目"]:
        k = v["专题"]
        需(k in 基线 and 指纹(d/k/"封存.json") == v["封存摘要"], "封存变动")
        x = 查封(d/k)
        需(all(v[n] == x.get(n) for n in v if n not in ("结果","封存摘要")) and
          v["结果"] == str((d/k/"结果.json").relative_to(项目)), "摘要与报告不符")
        if x["人工总分"] is not None:
            from 评审 import 验评
            a, 回执 = 读(d/k/"本人评价.json"), 读(d/k/"核准回执.json")
            需(not 模拟 and x["人工评价"] == a and a["总分"] == x["人工总分"] and
              回执["评价摘要"] == 指纹(d/k/"本人评价.json") and 回执["本人确认"] == a["声明"] and
              回执["成片摘要"] == x["成片摘要"] and 回执["审片人"] == a["审片人"], "评价回执异常")
            _, 上, _ = 读前次(x["依据批次"], k, x["原证据"])
            验评(a, 绑定(x["原证据"], x, x["依据批次"], False), False, 上["出表时间"])
        else:
            需(x["人工评价"] is None and x["达标"] is False, "未评记录被升级")
        if x["状态"] != "阻断待复核":
            with 原件(k, 预算(d/k)) as 输入:
                片 = 项目 / x["成片"]
                允许 = [输入[1], d/k/"校正版.mp4"]
                if x["依据批次"] and not 模拟:
                    允许.append(取批(x["依据批次"])/k/"校正版.mp4")
                需(x["原证据"] == 输入[0] and 片 in 允许 and 指纹(片) == x["成片摘要"], "输入或输出已变动")
    return {"批次": 编号, "模拟": 模拟, "完整性核查": True, "记录数": len(r["条目"]), "重新解码": False,
           "原记录状态": [v["状态"] for v in r["条目"]]}


def 待恢复(d):
    a = 读(d/"计划.json")
    需(a["命令"] in ("复测", "恢复") and not a["依据批次"] and a["模拟"] is 模拟
      and a["评测版本"] == 版本 and a["上限"] == 限制 and a["专题"] and len(set(a["专题"])) == len(a["专题"])
      and set(a["专题"]) <= 基线.keys(), "仅支持同版本、同限额的原件复测恢复")
    缺 = []
    for k in a["专题"]:
        p = d/k
        if not os.path.lexists(p/"封存.json"):
            缺.append(k)
        elif 查封(p)["状态"] == "阻断待复核":
            缺.append(k)
    return 缺


def 恢复(编号):
    需(not 模拟, "隔离演练请独立重跑")
    缺 = 待恢复(取批(编号))
    需(缺, "未发现缺失或故障项，未重复执行")
    return 执行批("恢复", 缺, 恢复自=编号)
