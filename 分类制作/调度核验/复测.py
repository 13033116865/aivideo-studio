"""一次一份证据。生产分发在审计事件处截停，完整 exec 只在隔离样本工程执行。"""
from collections import Counter
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import traceback

本处 = Path(__file__).resolve().parent
sys.path.insert(0, str(本处))
from 原件核对 import 样本, 根, 快照, 概况, 比对, 指纹, 证据

统一 = 根/"分类制作/统一入口"
解释器 = str(根/"运行依赖/调度环境/bin/python")
壳 = ["/bin/zsh", "-f"]
项目命令 = [*壳, str(统一/"运行.command")]
测试环境 = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "zh_CN.UTF-8",
          "TMPDIR": str(本处/"暂存"), "HOME": str(本处/"暂存"), "PYTHONDONTWRITEBYTECODE": "1",
          "OPENBLAS_NUM_THREADS": "1", "LANGSMITH_TRACING": "false"}
月, 季, 项, 教, 画, 企 = [s[0] for s in 样本]
线路 = {
    月: ("月球", "科学科普", "代码库/启动.command"),
    季: ("四季", "科学科普", "跨主题验证/运行.command"),
    项: ("Requests", "GitHub项目", "跨主题验证/运行.command"),
    教: ("教育教学", "教育教学", "分类制作/教育教学/运行.command"),
    画: ("画中画", "数字人画中画", "分类制作/画中画/运行.command"),
    企: ("企业宣传", "企业宣传", "分类制作/企业宣传/运行.command"),
}
演 = ["--演练"]
单 = ["--清单", "练习资料/核准清单.json"]
实列 = [(t, 演 if t in (教,画,企) else []) for t in 线路] + [(教, 单)]
结果 = []
片表 = []


def 写(p, 物):
    p.write_text(json.dumps(物, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def 记(组, 名, 成, **据):
    行 = {"组": 组, "项目": 名, "通过": bool(成), **据}
    结果.append(行)
    with (输出/"运行日志.jsonl").open("a", encoding="utf-8") as f:
        print(json.dumps(行, ensure_ascii=False), file=f)
    if not 成:
        print("失败", 组, 名, 据.get("错误", ""), flush=True, file=sys.stderr)
    return bool(成)


def 试(组, 名, 命令, 码, 验=lambda r: True):
    开 = time.monotonic()
    try:
        r = subprocess.run(命令, cwd=本处/"暂存", env=测试环境, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=105)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 记(组, 名, False, 参数=命令, 错误=str(e))
    try:
        ok = r.returncode == 码 and 验(r)
    except (ValueError, KeyError, IndexError, TypeError):
        ok = False
    return 记(组, 名, ok, 参数=命令, 预期退出码=码, 退出码=r.returncode, 输出=r.stdout,
             错误=r.stderr, 耗时秒=round(time.monotonic()-开, 3))


def 专题校验(题, 主, 参数):
    if 题 in (教,画):
        return [[*壳, str(主.with_name("校验.command")), *参数]]
    if 题 == 企:
        return [[*壳, str(主), "--仅校验", *参数]]
    return []


def 正常取证():
    for 题, 模式 in 实列:
        名, 类, 启 = 线路[题]
        主 = 根/启
        参 = ["--主题", 题, *模式]
        预期 = {"核验": 专题校验(题, 主, 参), "可执行文件": 壳[0], "最终参数": [*壳, str(主), *参]}
        试("真实分发截停", 名 + ("清单" if 模式 == 单 else ""),
           [解释器,"-B","-I",str(本处/"分发取证.py"),"--类型",类,*参], 0,
           lambda r: json.loads(r.stdout.splitlines()[-1]) == 预期 and not r.stderr)
    for 题, 路, 码, 词 in [(教, "练习资料/核准清单.json", 1, "不能覆盖清单数据"),
                          (企, "素材/内部原作/清单.json", 2, "内部素材必须显式")]:
        标 = 题 + (" 数据=1,2,3,4" if 题 == 教 else "")
        试("真实分发截停", 题+"拒绝清单",
           [解释器,"-B","-I",str(本处/"分发取证.py"),"--主题",标,"--清单",路], 码,
           lambda r: 词 in r.stderr and "最终参数" not in r.stdout)


def 真实预检():
    for 题, 模式 in 实列:
        名, 类, 启 = 线路[题]
        参 = ["--主题",题,*模式]
        证 = {教: '"均值": "17.75"' if 模式 == 单 else '"均值": "20"',
             画: '"校验通过": true', 企: "核准 内部演练"}.get(题,"仅核对已知题目")
        试("真实预检", 名 + ("清单" if 模式 == 单 else ""), [*项目命令,"--预检",*参], 0,
           lambda r: 证 in r.stdout and "预检通过" in r.stdout and 类 in r.stdout and
           启 in r.stdout and r.stdout.rstrip().endswith(json.dumps(参,ensure_ascii=False)) and not r.stderr)
    for 题, 路, 码, 词 in [(教+" 数据=0,9,20,98",单[1],1,"不能覆盖清单数据"),
                          (企,"素材/内部原作/清单.json",2,"内部素材必须显式"),
                          (企,"素材/核权登记.json",2,"清单未登记核权"),
                          (画,"素材/不存在.json",2,"不存在.json")]:
        试("真实预检", 题+"拒绝 "+路, [*项目命令,"--主题",题,"--清单",路,"--预检"], 码,
           lambda r: 词 in r.stderr and "预检通过" not in r.stdout)
    试("真实预检", "旧诊断只预检", [解释器,"-B","-I",str(统一/"路由.py"),"--主题",项], 0,
       lambda r: "预检通过" in r.stdout and 项 in r.stdout)
    for 脚 in ("验证.sh", "一键验证.sh"):
        试("真实预检", 脚+"拒绝传参", [*壳,str(统一/脚),"--主题",月], 2, lambda r:"不接受生产参数" in r.stderr)


def 参数反例(命令):
    基 = ["--主题",月]
    课 = ["--主题",教]
    列 = [
        ("无参",[]), ("缺主题值",["--主题"]), ("缺类型值",[*基,"--类型"]),
        ("缺清单值",[*课,"--清单"]), ("空题",["--主题="]), ("空白题",["--主题","  "]),
        ("主题控制符",["--主题",月+"\n"]), ("首尾空格",["--主题"," "+季]),
        ("空类型",[*基,"--类型="]), ("空清单",[*课,"--清单="]),
        ("题目重复",[*基,"--主题="+月]), ("类型重复",[*基,"--类型=科普","--类型","科普"]),
        ("重复演练",[*课,*演,*演]), ("重复清单",[*课,*单,*单]),
        ("重复预检",[*基,"--预检","--预检"]), ("演练给值",[*课,"--演练=否"]),
        ("预检给值",[*基,"--预检=1"]), ("演练与清单冲突",[*课,*演,*单]),
        ("类型缩写",[*基,"--类","科普"]), ("主题缩写",["--主",月]), ("预检缩写",[*基,"--预"]),
        ("演练缩写",[*课,"--演"]), ("清单缩写",[*课,"--清",单[1]]), ("不识别参数",[*基,"--发布"]),
        ("额外位置参数",[*基,"多一个"]), ("帮助混用",[*基,"--help"]), ("非法长选项",[*基,"---预检"]),
        ("不识别类型",[*基,"--类型","自然语言"]), ("拒绝透传自检",[*课,"--自检"]),
        ("拒绝透传技能验证",[*基,"--技能验证"]), ("拒绝透传仅校验",[*课,*演,"--仅校验"]),
        ("拒绝恢复",[*课,"--恢复","任意"]), ("混合科普",["--主题",月+"和四季"]),
        ("跨主题歧义",["--主题","四季与Requests"]), ("跨线拼接",["--主题",教+画,*演]),
        ("旧误收题目",["--主题","Requests库URL参数"]), ("纬度越限",["--主题","北纬80度的四季"]),
        ("未知子题",["--主题","月球上有水吗"]), ("短关键词",["--主题","月球"]),
        ("非法双词",["--主题","Requests 同名标签 示例=red fox extra"]),
        ("带命令字符",["--主题",项+"; echo 不可执行"]), ("网址",["--主题","Requests https://example.invalid"]),
        ("错误数据",["--主题",教+" 数据=0,4,7,100",*演]),
        ("拒绝其他企业",["--主题","未知品牌","--类型","企业宣传",*演]),
        ("拒绝替换人物题",["--主题","未授权讲师","--类型","画中画",*演]),
        ("类型不能放行未知课",["--主题","任意教学","--类型","教学",*演]),
    ]
    for 题, (名,类,_) in 线路.items():
        模式 = 演 if 题 in (教,画,企) else []
        列.append((名+"类型不符", ["--类型","科普" if 类!="科学科普" else "教学","--主题",题,*模式]))
        if 模式:
            列.append((名+"无料",["--主题",题]))
        else:
            列.extend([(名+"误带演练",["--主题",题,*演]), (名+"误带清单",["--主题",题,*单])])
    for 名, args in 列:
        for 预 in ([], ["--预检"]):
            试("参数反例", 名 + ("预检" if 预 else "生产"), [*命令,*预,*args], 2,
               lambda r: bool(r.stderr.strip()) and "探针" not in r.stdout and "预检通过" not in r.stdout)


def 隔离执行(d):
    # 单独工程只复制统一入口。替身启动器只输出 argv，绝不加载任何生产模块。
    base = d/"分类制作/统一入口"
    base.mkdir(parents=True)
    for 名 in ("运行.command","路由.py","调度.py"):
        shutil.copyfile(统一/名,base/名)
    py = d/"运行依赖/调度环境/bin/python"
    py.parent.mkdir(parents=True)
    py.symlink_to(解释器)
    锁 = d/"分类制作/企业宣传/缓存/制作锁"
    锁.parent.mkdir(parents=True)
    锁.touch()
    协议 = {}
    def 探针(p, 码=0):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('#!/bin/zsh -f\nprintf "%s\\0" "探针" "$0" "$@"\n' +
                     ('print -u2 -- "专题原始错误"\n' if 码 else "") + f'exit {码}\n')
        return 指纹(p)
    for 题, (名, 类, 启) in 线路.items():
        协议[名] = {"文件": {启: 探针(d/启)}}
        if 题 in (教,画):
            查 = str(Path(启).with_name("校验.command"))
            协议[名]["文件"][查] = 探针(d/查)
        if 题 == 企:
            协议[名]["支持仅校验"] = True
    表 = base/"协议摘要.json"
    写(表,协议)
    命令 = [*壳, str(base/"运行.command")]
    参数反例(命令)
    相 = "素材/内部 中文 清单.json"
    教资 = d/"分类制作/教育教学"/单[1]
    画资 = d/"分类制作/画中画"/相
    企资 = d/"分类制作/企业宣传"/相
    for p in (教资,画资,企资):
        p.parent.mkdir(parents=True)
        写(p, {"说明": "只用于内部转发测试，无授权效力"})
    变体 = [(教,"用电子表格求平均数 数据=0,5，20,99",演,"教程"),
          (项,"Requests 同名标签 示例=hot tea",[],"开源项目解说"),
          (季,"南纬25度的四季",[],"科普"), (月,"月相周期为什么比公转长",[],"科学"),
          (画,画,["--清单",相],"画中画"), (企,企,["--清单",相],"企业宣传片")]
    def 输出串(items):
        return "".join("\0".join(["探针", *v[2:]])+"\0" for v in items)
    for 主, 题, 模式, 类 in [(t,t,m,线路[t][1]) for t,m in 实列]+变体:
        线, _, 启 = 线路[主]
        参 = ["--主题",题,*模式]
        验 = 专题校验(主,d/启,参)
        args = [*命令,*模式,"--类型="+类,"--主题="+题]
        试("隔离实执", 题+" "+类+"生产"+str(模式), args, 0,
           lambda r: r.stdout == 输出串(验+[[*壳,str(d/启),*参]]) and not r.stderr)
        试("隔离实执", 题+" "+类+"预检"+str(模式), [*args,"--预检"], 0,
           lambda r: r.stdout.startswith(输出串(验)+"预检通过") and not r.stderr)
    for 别 in ("GitHub项目解说","GitHub 开源项目解说","GitHub 项目解说","开源解说","GitHub 项目","github","开源项目"):
        试("隔离实执", 别+"别名", [*命令,"--主题",项,"--类型",别], 0,
           lambda r:r.stdout == 输出串([[*壳,str(d/线路[项][2]),"--主题",项]]))
    for 题, 别 in ((画,"数字人"),(企,"品牌宣传"),(教,"教学"),(月,"科技知识科普"),(季,"科技科普"),
                   (企,"企业商业宣传片"),(企,"企业商业宣传")):
        模式 = [] if 题 in (月,季) else 演
        试("隔离实执", 别+"别名", [*命令,"--主题",题,"--类型",别,*模式,"--预检"],0,
           lambda r:线路[题][1] in r.stdout)
    for p in [base/"路由.py"]:
        试("隔离实执","旧路由禁止生产",[解释器,"-B","-I",str(p),"--主题",月],0,
           lambda r:"预检通过" in r.stdout and "探针" not in r.stdout)

    素 = 画资.parent
    (素/"软链接.json").symlink_to(画资)
    (素/"目录链接").symlink_to(素.parent/"演示",target_is_directory=True)
    (素.parent/"演示").mkdir()
    写(素.parent/"演示/清单.json",{"测试": True})
    (素/"坏链.json").symlink_to("缺失文件.json")
    (素/"目录.json").mkdir()
    (素/"空白.json").touch()
    os.mkfifo(素/"管道.json")
    (素/"硬链.json").hardlink_to(素.parent/"演示/清单.json")
    for 路 in ("../清单.json","素材/../素材/内部 中文 清单.json","素材/./内部 中文 清单.json","素材//内部 中文 清单.json",
              "素材/软链接.json","素材/坏链.json","素材/目录链接/清单.json","素材/空白.json","素材/管道.json",
              "素材/硬链.json","素材/目录.json","素材/缺失文件.json","素材/资料.txt","素材/清单.json/","素材/外:部.json",
              str(画资),"/tmp/清单.json","https://example.invalid/清单.json","素材/..\\清单.json","练习资料/核准清单.json"):
        试("清单路径",路,[*命令,"--主题",画,"--清单",路],2,
           lambda r: bool(r.stderr.strip()) and "探针" not in r.stdout)

    企启 = 线路[企][2]
    锁.unlink()
    试("异常与退出码","企业缺锁时禁建锁",[*命令,"--主题",企,*演,"--预检"],2,
       lambda r:"制作锁" in r.stderr and "探针" not in r.stdout and not 锁.exists())
    锁.touch()
    del 协议["企业宣传"]["支持仅校验"]
    写(表,协议)
    试("异常与退出码","未支持仅校验禁止探测",[*命令,"--主题",企,*演,"--预检"],2,
       lambda r: "缺少已核实" in r.stderr and "探针" not in r.stdout)
    协议["企业宣传"]["支持仅校验"] = True
    写(表,协议)
    探针((d/企启).with_name("校验.command"))
    试("异常与退出码","新出现的未登记校验不调用",[*命令,"--主题",企,*演,"--预检"],2,
       lambda r:"尚未核实" in r.stderr and "探针" not in r.stdout)
    教启 = 线路[教][2]
    教验 = str(Path(教启).with_name("校验.command"))
    协议["教育教学"]["文件"][教验] = 探针(d/教验,37)
    写(表,协议)
    for 预 in ([],["--预检"]):
        试("异常与退出码","核验错误原样返回"+str(预),[*命令,"--主题",教,*演,*预],37,
           lambda r: "专题原始错误" in r.stderr and str(d/教启) not in r.stdout and "预检通过" not in r.stdout)
    (d/教验).unlink()
    试("异常与退出码","核验缺失不回退",[*命令,"--主题",教,*演],2,
       lambda r:"校验.command" in r.stderr and "探针" not in r.stdout)
    月启 = 线路[月][2]
    码 = 探针(d/月启,43)
    试("异常与退出码","入口指纹改变拒绝",[*命令,"--主题",月,"--预检"],2,
       lambda r:"改变" in r.stderr and "探针" not in r.stdout)
    协议["月球"]["文件"][月启] = 码
    写(表,协议)
    试("异常与退出码","生产错误原样返回",[*命令,"--主题",月],43,
       lambda r: r.stderr=="专题原始错误\n" and r.stdout==输出串([[*壳,str(d/月启),"--主题",月]]))
    (d/月启).rename(d/"原启动")
    (d/月启).symlink_to(d/"原启动")
    试("异常与退出码","链接启动器拒绝",[*命令,"--主题",月],2,
       lambda r:"链接" in r.stderr and "探针" not in r.stdout)


def 报告():
    总 = len(结果)
    好 = sum(t["通过"] for t in 结果)
    条 = [f"# 调度专项复测 · {好}/{总} 项通过", "", 时间, "",
         "范围为本人本机非商业评估。只读原件，未调用生产渲染。", "",
         "[实际命令、标准输出、标准错误和退出码](运行日志.jsonl) · [保护范围与摘要](快照对比.json) · [协议与代码版本](运行版本.json) · [原片参数](成片复核.json)", "",
         "| 检查 | 通过 | 总数 |", "|---|---:|---:|"]
    for 组, 数 in Counter(t["组"] for t in 结果).items():
        条.append(f'| {组} | {sum(t["通过"] for t in 结果 if t["组"]==组)} | {数} |')
    条 += ["", "## 如何理解结果", "",
          "- 真实预检通过统一命令执行。月球、四季、Requests 只做受控题目、入口和协议文件核对。另在禁写、断网沙盒里调用原选题及资料函数，未调用技能验证或自检。",
          "- 真实分发截停运行原调度模块和各线核验，在 Python 的 os.exec 审计事件处截停生产。比较可执行文件、脚本绝对路径、核验次数及参数数组。",
          "- 隔离实执在带中文空格的临时工程复制同一份统一命令和调度程序，以只回显参数的启动器取代视频生产端。按空字符逐项比对，单独检查下游错误和退出码。模拟文件仅用于测试转发。",
          "- 保护区逐项比对文件名、类型、权限、文件编号、大小、修改时间及普通文件 SHA-256，链接只记录目标。跳过 .git 和 node_modules。若其他制作并发改动受保护目录，该轮按差异报告，需在空闲时重验。",
          "- 成片行核对已有任务与交付记录、媒体头、抽帧文件和指纹。未重跑全片解码、全流程生产或人工听审。真人与品牌实拍授权仍待材料。",""]
    if 快表:
        条 += ["## 既有任务与文件", "", "| 范围 | 预检前 | 预检后 | 复测后 |", "|---|---:|---:|---:|"]
        for k, v in 快表["前"].items():
            if "任务" in v:
                条.append("| "+k+" | "+" | ".join(str(len(快表[s][k]["任务"])) for s in ("前","预检后","末"))+" |")
        条 += ["", f'预检前共 {sum(x["条目"] for x in 快表["前"].values())} 项。预检差异 {len(快表["预检差异"])} 项，整轮差异 {len(快表["整轮差异"])} 项。', ""]
    if 片表:
        条 += ["## 原有六片", "", "| 主题 | 视频帧数 | 已有质检项数 | 原件 |","|---|---:|---:|---|"]
        for x in 片表:
            链 = " · ".join(f'[{k}](../../../../{x[k]})' for k in ("成片","抽帧","交付"))
            条.append(f'| {x["主题"]}{"（内部演练）" if x["内部演练"] else ""} | {x["帧数"]} | {x["已有技术项数"]} | {链} |')
    条 += ["","## 失败项",""]+[f'- {t["组"]} · {t["项目"]}' for t in 结果 if not t["通过"]]
    if 好 == 总:
        条.append("本轮未发现失败项。")
    (输出/"自动化测试报告.md").write_text("\n".join(条)+"\n",encoding="utf-8")
    print(f"{好}/{总} 项通过 · {输出/'自动化测试报告.md'}", flush=True)
    return int(总 == 0 or 好 != 总)


def 执行():
    print("检查隔离分发、参数反例和退出码", flush=True)
    with TemporaryDirectory(dir=本处/"暂存", prefix="内部 仅转发 ") as tmp:
        隔离执行(Path(tmp))
    if not all(x["通过"] for x in 结果):
        raise ValueError("隔离用例未通过，暂停真实入口测试")
    试("协议复读","稳定基线",["/usr/bin/git","--no-optional-locks","-C",str(根/"代码库"),"rev-parse","HEAD"],0,
       lambda r:r.stdout.strip()=="4bb1abcafb830aaf55acab6aed01d60cb37fcf98")
    for f in sorted({k for t in json.loads((统一/"协议摘要.json").read_text()).values()
                     for k in t["文件"] if k.endswith(".command")}):
        试("协议复读",f+"语法", [*壳,"-n",str(根/f)],0)
    试("协议复读","只读源码复读21个题目及3个拒绝样例",["/usr/bin/sandbox-exec","-p",
       '(version 1)(allow default)(deny file-write*)(allow file-write* (literal "/dev/null"))(deny network*)',
       "/usr/bin/env","专题只读比对=启用",解释器,"-B","-I",str(本处/"协议复读.py")],0,
       lambda r: sum(map(len,json.loads(r.stdout).values()))==21)
    print("逐项核对真实预检前后文件",flush=True)
    前 = 快照()
    真实预检()
    后 = 快照()
    预检差 = 比对(前,后)
    记("原件保护","预检前后", not 预检差, 差异=预检差)
    print("截停真实生产分发并复读已有六片",flush=True)
    正常取证()
    for i, (t,_,_) in enumerate(样本):
        try:
            x = 证据(i)
            片表.append(x)
            记("既有成片", t, True, 证据=x)
        except Exception as e:
            记("既有成片", t, False, 错误=str(e))
    末 = 快照()
    全差 = 比对(前,末)
    记("原件保护","整轮真实调用前后", not 全差, 差异=全差)
    快表.update({"前": 概况(前), "预检后": 概况(后), "末": 概况(末), "预检差异": 预检差, "整轮差异": 全差})
    写(输出/"快照对比.json",快表)


if __name__ == "__main__":
    if len(sys.argv) != 1 or not sys.flags.dont_write_bytecode or not sys.flags.isolated:
        sys.exit("只用 zsh 分类制作/调度核验/复测.command 无参启动")
    for p in (本处/"暂存", 本处/"记录"):
        if p.resolve()!=p or not p.is_dir():
            sys.exit("暂存或记录目录异常")
    锁 = (本处/"复测.py").open("rb")
    try:
        fcntl.flock(锁, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("已有复测运行，请等本轮结束")
    时间 = datetime.now().astimezone().isoformat(timespec="seconds")
    输出 = 本处/"记录"/datetime.now().strftime("复测%Y%m%d日%H%M%S时%f")
    输出.mkdir()
    print(输出,flush=True)
    快表 = {}
    版本表 = {str(p.relative_to(根)):指纹(p) for d in (统一,本处) for p in sorted(d.iterdir())
            if p.is_file() and p.suffix in (".py",".command",".sh",".json")}
    写(输出/"运行版本.json",{"时间":时间,"解释器":sys.executable,"版本":sys.version,"源码":版本表,
                        "协议":json.loads((统一/"协议摘要.json").read_text())})
    try:
        执行()
    except Exception:
        记("运行","未完成",False,错误=traceback.format_exc())
    写(输出/"成片复核.json",片表)
    sys.exit(报告())
