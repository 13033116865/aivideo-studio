"""只读复核本次交付快照。用 FFmpeg 视频流哈希和单独音频扫描交叉核对。"""
from pathlib import Path
from datetime import datetime
import os
import hashlib
import json
import re
import subprocess
import sys

根 = Path(__file__).resolve().parents[2]
区 = 根/"质量评测"
正式 = "批次202612270036487df03a478db1"
模拟 = {"开源解说": "批次20261227003721621b9c608a3e", "教育":"批次202612270036091350826a8bd6"}
报告 = 区/"隔离演练/反例2026122700372190583df57c/测试报告.json"


def 要求(ok, msg):
    if not ok:
        raise ValueError(msg)


def 摘要(p):
    要求(p.resolve(strict=True) == p and p.is_relative_to(根) and p.stat().st_nlink == 1, "异常路径")
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def 读取(p):
    要求(摘要(p) and p.stat().st_size < 1024**2, "文件过大")
    return json.loads(p.read_text())


def 运行(cmd, stderr=False):
    r = subprocess.run(cmd, cwd=根, capture_output=True, stdin=subprocess.DEVNULL, timeout=60, check=True,
                       env={"HOME": str(区), "TMPDIR": str(区), "PATH":"/usr/bin:/bin:/opt/homebrew/bin",
                            "LANG":"zh_CN.UTF-8","GIT_OPTIONAL_LOCKS":"0"})
    return (r.stderr if stderr else r.stdout).decode().strip()


def 复验(批, 演练):
    r = json.loads(运行(["/bin/zsh","质量评测/运行.command","核查演练" if 演练 else "核查",批]))
    要求(r["完整性核查"] and r["模拟"] is 演练 and set(r["原记录状态"]) == {"技术通过待人工"}, "批次异常")
    return r


def 复读(q):
    p = 根/q["成片"]
    要求(摘要(p) == q["成片摘要"], "媒体变更")
    基 = ["/opt/homebrew/bin/ffmpeg", "-nostdin","-nostats","-hide_banner","-xerror","-threads","2",
         "-protocol_whitelist","file,pipe","-i",str(p)]
    v = 运行(基+["-map","0:v:0","-c:v","copy","-f","hash","-hash","sha256","-"])
    log = 运行(基+["-map","0:a:0","-af","ebur128=peak=true","-f","null","-"], True)
    i = float(re.findall(r"I:\s+(-?[0-9.]+) LUFS",log)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[0-9.]+) dBFS",log)[-1])
    要求(i == q["媒体统计"]["综合响度"] and peak == q["媒体统计"]["真峰"], "音频读数不符")
    return {"视频流散列":v,"综合响度":i,"真峰":peak,"成片":q["成片"],"成片摘要":q["成片摘要"]}


def main():
    要求(根 == Path("/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室"), "根目录错误")
    t = 读取(报告)
    要求(t["媒体批次"] == 模拟["开源解说"] and t["模拟"] and t["通过"] == t["总计"] == len(t["条目"]) and
       all(i["通过"] for i in t["条目"]) and all(摘要(区/"测试"/n) == h for n,h in t["测试源码"].items()), "测试失效")
    记录 = {"复核时间":datetime.now().astimezone().isoformat(),"批次": [复验(正式,False)],"正式":{},"隔离演练":{},
          "反例报告":str(报告.relative_to(根)), "通过测试":t["通过"],"正式人评条数":0,"自动发布":False}
    git = ["/usr/bin/git","--no-optional-locks","-C","代码库"]
    记录["稳定版本"] = 运行(git+["rev-parse","HEAD"])
    要求(记录["稳定版本"] == "4bb1abcafb830aaf55acab6aed01d60cb37fcf98" and
       not 运行(git+["status","--porcelain"]), "稳定工程有变化")
    记录["工具"] = 运行(["/opt/homebrew/bin/ffmpeg","-version"]).splitlines()[0]
    base = 读取(区/"程序/原件基线.json")
    记录["原件基线摘要"] = 摘要(区/"程序/原件基线.json")
    for k, n in base.items():
        d = 区/"正式记录"/正式/k
        x, q = 读取(d/"结果.json"), 读取(d/"原件复测/复测.json")
        要求(not x["模拟"] and not q["模拟"] and x["技术通过"] and not x["达标"] and
           x["人工总分"] is x["人工评价"] is None and not x["已返工"] and
           all(x["原证据"]["原检查"].values()) and all(x["检查"].values()) and
           q["成片"] == n["目录"]+"/"+n["成片"] and x["成片摘要"] == 摘要(根/q["成片"]), "成片状态异常")
        要求(all(摘要(根/f) == h for f,h in n["指纹"].items()), "基线变化")
        记录["正式"][k] = {"成片":q["成片"],"原检查数":len(x["原证据"]["原检查"]),
                   "复测数":len(x["检查"]),"核对文件":x["原证据"]["核对文件数"],"帧数":x["帧数"],
                   "响度":q["媒体统计"]["综合响度"],"真峰":q["媒体统计"]["真峰"],"音画差秒":q["音画差秒"],
                   "旁白相关":q["包络相关"],"预算":x["预算"],"成片摘要":x["成片摘要"],"状态":x["状态"]}
        if k not in 模拟:
            continue
        记录["批次"].append(复验(模拟[k],True))
        p = 区/"隔离演练"/模拟[k]/k
        y, a = 读取(p/"结果.json"), 读取(p/"模拟人评永不入库.json")
        组 = [读取(p/f/"复测.json") for f in ("原件复测","缺陷复测","校正复测")]
        要求(y["模拟"] and y["已返工"] and y["人工总分"] is None and not y["达标"] and
           y["预算"]["返工次数"] == 1 and a["总分"] == 84 and a["成片摘要"] == 组[1]["成片摘要"] and
           all(u["模拟"] for u in 组) and 组[0]["通过"] and 组[2]["通过"] and 组[1]["通过"] == (k=="教育"),
           "模拟判断异常")
        影片 = [复读(u) for u in 组]
        要求(len({i["视频流散列"] for i in 影片}) == 1 and len({i["成片摘要"] for i in 影片}) == 3 and
           all(q[n] == u[n] for n in ("帧数","音轨采样数","章节","视频包与时码摘要") for u in 组), "画面或时间基准改变")
        记录["隔离演练"][k] = {"独立复读":影片, "章节数":len(q["章节"]), "预算":y["预算"], "评分传承":False}
    要求(len(记录["正式"]) == 6 and len(记录["隔离演练"]) == 2, "数量不符")
    记录["合计帧数"] = sum(v["帧数"] for v in 记录["正式"].values())
    记录["角色产物数"] = sum(v["核对文件"] for v in 记录["正式"].values())
    记录["复核结论"] = "本次技术证据一致，未进行人工实看实听"
    print(json.dumps(记录,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
