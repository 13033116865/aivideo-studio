"""只读当前子进程声明的任务。无编号、交付不完整或成绩缺失都停止，绝不按目录时间猜测。"""
import hashlib
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess

根 = Path(__file__).resolve().parents[1]
旧区 = {"月球": "产出视频", "四季": "跨主题验证/生产任务", "Requests": "跨主题验证/生产任务",
       "教育教学": "分类制作/教育教学/生产任务", "画中画": "分类制作/画中画/生产任务",
       "企业宣传": "分类制作/企业宣传/交付"}
编号 = r"任务[0-9a-f]{32}"
批次 = r"[0-9]{14}[0-9a-f]{8}"


def 需(ok, 原因):
    if not ok:
        raise ValueError(原因)


def 文件(p, 上限=6_000_000):
    需(p.is_relative_to(根) and ".." not in p.parts and p.resolve(strict=True) == p
      and p.is_file() and p.stat().st_nlink == 1 and 0 < p.stat().st_size <= 上限,
      f"不接受重定向、空文件或异常大小 {p.name}")
    return p


def 读(p):
    return json.loads(文件(p).read_bytes())


def 指纹(p):
    with 文件(p, 1_000_000_000).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def 唯一(行, 式):
    结果 = [m[1] for x in 行 if (m := re.fullmatch(式, x))]
    需(len(结果) == 1, "本次生产缺少唯一有效回执，不能认定出片")
    return 结果[0]


def 旧片(名, 题, 证, 行):
    号 = 唯一(行, rf"任务编号 ({编号})")
    d = 根 / 旧区[名] / 号
    项, 交 = 读(d / "任务.json"), 读(d / "交付.json")
    需(项["编号"] == 交["任务"] == 号 and 项["主题"] == 题 and 项["版本"] == 交["版本"]
      and 项["用途"] == "本人私用非商业评估" and 项["联网"] is False and 项["发布"] is False,
      "任务、主题、版本或用途不符")
    需(re.fullmatch(r"(?:09|10)号视频剪辑师第[1-9][0-9]?次/成片\.mp4", 交["成片"]), "成片路径不符合协议")
    片 = d / 交["成片"]
    哈 = 指纹(片)
    if 名 in ("教育教学", "企业宣传", "画中画"):
        if 名 == "教育教学":
            依据, 键 = 读(d / "01号总导演第1次/版本依据.json")["输入"], "清单指纹"
        elif 名 == "企业宣传":
            依据, 键 = 读(d / "依据.json"), "清单摘要"
        else:
            依据, 键 = 项, "清单SHA256"
            需(交["通过"] is True and 交["成片SHA256"] == 哈, "画中画回执不符")
        需(依据["演练"] is 证["演练"] and (证["演练"] or 依据[键] == 证["清单摘要"]), "演练标记或授权清单不符")
        需(读(片.with_name("剪辑.json"))["成片摘要"] == 哈, "剪辑摘要不符")
    return 片, 哈, 交["质检"], 交["质检"]["帧数"]


def 行星片(题, 证, 行):
    号 = 唯一(行, rf"处理 ({编号})")
    需(证["任务"] == 号, "行星任务号不符")
    回 = json.loads(唯一(行, r"(\{.*\})"))
    d = 根 / "自主选题/制作任务" / 号
    v = 根 / "星球动画/制作任务" / 号
    选 = 读(d / "选题.json")
    需(选["主题"] == 题 and all(选[k] == 证[k] for k in ("指标", "星球", "快照")), "选题与离线依据不符")
    收, 交, 质 = 读(d / "成片验收.json"), 读(v / "交付.json"), 读(v / "质检.json")
    片, 分 = v / "成片.mp4", d / "分镜.json"
    哈 = 指纹(片)
    需(回["任务"] == 交["任务"] == 号 and 回["分镜"] == str(分.relative_to(根))
      and 回["分镜摘要"] == 收["分镜摘要"] == 交["分镜摘要"] == 指纹(分)
      and 回["成片"] == 收["成片"] == 交["成片"] == str(片.relative_to(根))
      and 回["摘要"] == 收["摘要"] == 交["摘要"] == 交["文件"]["成片.mp4"] == 哈
      and 交["技术通过"] is True and 交["较大"] == 证["较大"] and Decimal(str(交["约倍数"])) == Decimal(证["约倍数"])
      and 收["交付摘要"] == 指纹(v / "交付.json") and 交["帧数"] == 质["解码帧数"]
      and 收["检查项数"] == len(质["检查"]), "行星分镜、回执、结论或成片不符")
    for k, n in (("质检摘要", "质检.json"), ("字幕摘要", "字幕.srt")):
        需(收[k] == 交["文件"][n] == 指纹(v / n), n + " 摘要不符")
    return 片, 哈, 质, 交["帧数"]


def 开源片(证, 行):
    号 = 唯一(行, rf"目录 运行记录/(操作{批次})")
    作 = 唯一(行, rf"目录 作品/(制作{批次})")
    需(唯一(行, rf"完成 (操作{批次})") == 号, "开源操作号不符")
    d = 根 / "开源研读/运行记录" / 号
    v = 根 / "开源研读/作品" / 作
    项, 态, 研 = 读(d / "任务.json"), 读(d / "状态.json"), 读(v / "研究.json")
    源 = 读(d / "来源定位.json")
    需(源["在线"] is False and 源["指定入口"] == 证["入口"] and 源["快照"] == 证["快照"]
      and 源["提交"] == 证["提交"] and 源["摘要"] == 证["快照摘要"], "开源离线来源记录不符")
    交, 质 = 读(v / "交付.json"), 读(v / "验收/技术质检.json")
    片 = v / "成片.mp4"
    哈 = 指纹(片)
    需(态["完成"] is True and 态["操作"] == 项["操作"] == "制作" and 项["作品"] == 交["作品"] == 作
      and 项["快照"] == 交["快照"] == 证["快照"] and 交["来源摘要"] == 项["摘要"] == 证["快照摘要"]
      and all(研[k] == 证[k] for k in ("仓库", "提交", "快照摘要", "许可"))
      and 研["路径"][0]["函数"] == 项["入口"] == 证["入口"] and [x["调用"] for x in 研["路径"]] == 证["调用"]
      and 交["用途"] == "本人本机非商业私用" and 交["技术通过"] is True and 交["视频"] == 片.name
      and 交["技术证据"] == "验收/技术质检.json" and 交["字幕"] == "字幕.srt"
      and 交["视频摘要"] == 质["成片摘要"] == 哈, "开源操作、出处、成绩或视频摘要不符")
    文件(v / "字幕.srt")
    return 片, 哈, 质, 质["帧数"]


def 核对(名, 题, 证, 行):
    if 名 in 旧区:
        片, 哈, 质, 帧 = 旧片(名, 题, 证, 行)
    elif 名 == "行星":
        片, 哈, 质, 帧 = 行星片(题, 证, 行)
    else:
        片, 哈, 质, 帧 = 开源片(证, 行)
    项 = 质["检查"]
    需(质["通过"] is True and isinstance(项, dict) and 项 and all(x is True for x in 项.values())
      and type(帧) is int and 帧 > 0, "技术成绩缺失或未全部通过")
    # 只读本机 MP4 容器头。旧三题没有随片摘要，保留本次实算值。
    命令 = ["/opt/homebrew/bin/ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
          "-show_entries", "stream=codec_type,codec_name,nb_frames", "-of", "json", str(片)]
    流 = json.loads(subprocess.check_output(命令, timeout=20))["streams"]
    需([int(s["nb_frames"]) for s in 流 if s["codec_type"] == "video"] == [帧]
      and any(s["codec_type"] == "audio" for s in 流), "成片缺少音视频或帧数不符")
    return dict(成片=str(片.relative_to(根)), SHA256=哈, 帧数=帧, 技术通过项数=len(项), 人工复核="待本人完整视听，未评分")
