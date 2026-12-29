"""复用稳定分析函数。仅本进程为其替换外部命令执行器，退出后原样恢复。"""
import math
import os
import re
import subprocess
import time
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
from 边界 import 指纹, 读, 写, 新建, 验路, 需, 限制, 项目, 解析, 模拟
from 原件 import 通用
import 成片检查
from 核对 import 摘要


class 媒体:
    def __init__(self, 账, 输入, 工具):
        self.账 = 账
        self.证, self.片, self.声, self.镜 = 输入
        self.准读 = {self.片, self.声}
        self.日志 = 工具
        self.视频 = self.视频摘要(self.片)

    def 执行(self, 参数, 目录=None, 超时=60, 日志=None):
        工具, *args = list(map(str, 参数))
        需(工具 in ("ffmpeg", "ffprobe") and 目录 is None, "工具不允许")
        探 = 工具 == "ffprobe"
        位置 = len(args)-1 if 探 else args.index("-i")+1
        源 = next((p for p in self.准读 if str(p) == args[位置]), None)
        需(源 and 验路(源).stat().st_size <= 限制["单片字节"], "非授权媒体输入")
        if not 探 and args[-1] != "-":
            目标 = Path(args[-1])
            需(目标.is_relative_to(self.账.d) and 验路(目标.parent, True) and not os.path.lexists(目标)
              and re.fullmatch(r"抽帧\d+\.png|降响度副本\.mp4|校正版\.mp4", 目标.name), "输出文件不合规或已存在")
            if "-y" in args:
                args[args.index("-y")] = "-n"
        前缀 = ["/opt/homebrew/bin/"+工具, "-protocol_whitelist", "file,pipe", "-threads", "2"]
        if not 探:
            前缀 += ["-filter_threads", "2", "-nostdin"]
        self.账.调用 += 1
        需(self.账.调用 <= 限制["工具次数"], "工具次数超限")
        秒 = min(超时, self.账.检查(源.stat().st_size, 2**20))
        t = time.monotonic()
        条 = {"命令": 前缀 + args, "退出码": None}
        self.日志.append(条)
        try:
            r = subprocess.run(前缀 + args, stdin=subprocess.DEVNULL, capture_output=True, timeout=秒)
            条["退出码"] = r.returncode
        finally:
            条["秒"] = round(time.monotonic()-t, 3)
        if 日志:
            需(日志.name == "完整解码.log" and 日志.is_relative_to(self.账.d) and 验路(日志.parent, True), "日志越界")
            with 日志.open("xb") as f:
                f.write(r.stdout + b"\n" + r.stderr)
        需(r.returncode == 0, 工具 + " 失败 " + r.stderr.decode(errors="replace")[-500:])
        self.账.检查()
        return r.stdout

    def 视频摘要(self, p):
        t = 解析(self.执行(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets",
            "-show_streams", "-show_chapters", "-show_data_hash", "sha256", "-show_entries",
            "packet=pts,dts,duration,data_hash:stream=extradata_hash,time_base,codec_name,width,height",
            "-of", "json", p]))
        包 = t["packets"]
        基 = Fraction(t["streams"][0]["time_base"])
        需(len(包) == self.证["原帧数"] and len(t["streams"]) == 1 and t["streams"][0]["extradata_hash"]
          and all(a["data_hash"].startswith("SHA256:") and 基*a["duration"] == Fraction(1,24)
                  and type(a["dts"]) is int for a in 包)
          and sorted(基*a["pts"] for a in 包) == [Fraction(i,24) for i in range(len(包))],
          "视频包或逐帧时码不符")
        章节 = [[c["start_time"], c["end_time"], c["tags"]["title"]] for c in t["chapters"]]
        return {"视频包数": len(包), "视频包与时码摘要": 摘要([str(基),包]), "编码参数摘要": t["streams"][0]["extradata_hash"], "章节": 章节}

    def 复测(self, p, 名):
        d = 新建(self.账.d / 名)
        需(p == self.片 or (p.is_relative_to(self.账.d) and p.name in ("校正版.mp4","降响度副本.mp4"))
          or (not 模拟 and p.name == "校正版.mp4" and p.parent.name == self.证["专题"]
              and p.parent.parent.parent == self.账.d.parent.parent), "复测来源越界")
        初 = 指纹(p)
        需(p != self.片 or 初 == self.证["原片摘要"], "原片已变更")
        self.准读.add(p)
        图 = self.视频摘要(p)
        需(图 == self.视频, "视频包、时码、编码参数或章节发生变化")
        with patch.object(成片检查, "执行", self.执行):
            q = 成片检查.分析(p, self.声, d, self.镜, self.证["原帧数"])
        需(q["检查"].keys() == 通用, "通用检查缺失")
        轨 = 读(d / "媒体参数.json")["streams"]
        a = next(s for s in 轨 if s["codec_type"] == "audio")
        n = Fraction(a["time_base"])*a["duration_ts"]*48000
        需(n.denominator == 1 and n <= 60*48000 and int(a["channels"]) == 1, "音轨采样规格异常")
        q["检查"]["单声道同步起点"] = all(float(u["start_time"]) == 0 for u in 轨 if u["codec_type"] in ("video","audio"))
        if self.证["专题"] == "画中画":
            q["检查"]["采样数与画面一致"] = n == self.证["原帧数"]*2000
        q["通过"] = all(q["检查"].values())
        需(初 == 指纹(p), "复测期间成片发生变化")
        q.update(图, 模拟=模拟, 成片=str(p.relative_to(项目)), 成片摘要=初, 音轨采样数=int(n),
                 未通过=[k for k,v in q["检查"].items() if not v], 证据目录=str(d.relative_to(项目)))
        写(d / "复测.json", q)
        return q

    def 转制(self, q, 名, 滤镜):
        源, 目标 = 项目 / q["成片"], self.账.d / 名
        需(源 in self.准读 and 指纹(源) == q["成片摘要"], "输入片已变化")
        n = q["音轨采样数"]
        链 = 滤镜 + f",aresample=48000,apad=whole_len={n},atrim=end_sample={n},asetpts=N/SR/TB"
        self.账.检查(写入=限制["单片字节"])
        self.执行(["ffmpeg","-v","error","-xerror","-i",源,"-map","0:v:0","-map","0:a:0","-map_chapters","0",
                 "-c:v","copy","-af",链,"-c:a","aac","-b:a","192k","-ar","48000","-movie_timescale","720000",
                 "-metadata", "comment="+("仅隔离演练，非人工评分或核准，禁止外发" if 模拟 else "仅本人私用，返工版须重新审片，禁止外发"),
                 "-movflags","+faststart","-fs",限制["单片字节"],"-n",目标])
        需(指纹(源) == q["成片摘要"] != 指纹(目标), "来源或输出指纹不符")
        return 目标

    def 降响(self, q, 轻声=False):
        需(模拟 and q["通过"] and q["成片摘要"] == self.证["原片摘要"], "降响只用于隔离演练")
        return self.转制(q, "降响度副本.mp4", "volume=-3dB" if 轻声 else "volume=-12dB")

    def 校正(self, q, 目标, 人工偏轻=False):
        需(目标 in (-17, -16) and 可校正(q, 人工偏轻) == 目标, "不允许自动调音")
        self.账.登记返工()
        写(self.账.d / "返工开始.json", {"目标LUFS": 目标, "原摘要": q["成片摘要"], "次数": 1, "模拟": 模拟})
        基 = f"loudnorm=I={目标}:TP=-1.8:LRA=9"
        # 用 loudnorm 自身的测量值做第二遍校正，避免用一位小数的 ebur128 读数推算增益。
        源 = 项目 / q["成片"]
        需(指纹(源) == q["成片摘要"], "测量前媒体变动")
        日志 = self.账.d / "响度初测"
        新建(日志)
        self.执行(["ffmpeg","-hide_banner","-nostats","-xerror","-i",源,"-vn","-af",基+":print_format=json",
                 "-f","null","-"], 日志=日志/"完整解码.log")
        内容 = (日志/"完整解码.log").read_text()
        实测 = 解析(内容[内容.rindex("{"):内容.rindex("}")+1])
        项 = {"measured_I":"input_i", "measured_LRA":"input_lra", "measured_TP":"input_tp",
             "measured_thresh":"input_thresh", "offset":"target_offset"}
        需(all(math.isfinite(float(实测[v])) for v in 项.values()), "响度测量不可用")
        链 = 基 + ":linear=true" + "".join(f":{k}={float(实测[v])}" for k,v in 项.items())
        写(日志/"两遍参数.json", {"初测": 实测, "滤镜": 链})
        p = self.转制(q, "校正版.mp4", 链)
        后 = self.复测(p, "校正复测")
        比较 = {k: [q[k], 后[k]] for k in ("成片", "成片摘要", "未通过", "帧数", "音轨采样数", "音画差秒",
                "包络相关", "视频包与时码摘要", "媒体统计")}
        比较["模拟"] = 模拟
        比较["复测达标"] = 后["通过"] and 后["音轨采样数"] == q["音轨采样数"] and abs(后["媒体统计"]["综合响度"]-目标) <= .6
        写(self.账.d/"返工对比.json", 比较)
        需(比较["复测达标"], "校正后复测未达标，次数已尽，停止待复核")
        return 后


def 可校正(q, 人工偏轻):
    i = q["媒体统计"]["综合响度"]
    if i is not None and -40 <= i < -22 and q["未通过"] == ["响度"]:
        return -17
    if q["通过"] and 人工偏轻 and i is not None and -22 <= i <= -16.8:
        return -16
    return None
