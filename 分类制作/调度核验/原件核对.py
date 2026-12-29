"""只读复核现有六片，快照不跟随链接。"""
from pathlib import Path
import hashlib
import json
import os
import stat
import subprocess

根 = Path(__file__).resolve().parents[2]
样本 = [
    ("月球也会自转吗？", "产出视频/任务989dc4a9f8324cd2bb3dfade315f49e2", 823),
    ("为什么会有四季", "跨主题验证/生产任务/任务e0c840c685374abeb99e084be25d79b3", 1064),
    ("GitHub 开源项目解说 · Python Requests 如何把参数变成网址", "跨主题验证/生产任务/任务6146fa696b254883b42cda8d9defbd5d", 806),
    ("用电子表格计算平均数", "分类制作/教育教学/生产任务/任务c023e1a3d4e945ca96c94ed83a4631fc", 1217),
    ("影子为什么会变长", "分类制作/画中画/生产任务/任务2fd2f9baa8d54c86af35c90c27a71c25", 554),
    ("弧汐光影海报台", "分类制作/企业宣传/交付/任务6280d2eda5be47c79f3cf0fc9c2f991f", 480),
]
任务区 = ["产出视频", "跨主题验证/生产任务", "分类制作/教育教学/生产任务",
       "分类制作/画中画/生产任务", "分类制作/企业宣传/交付"]
保护区 = 任务区 + ["代码库", "知识库", "交付成果", "跨主题验证/候选程序", "跨主题验证/验收资料",
                  "跨主题验证/运行记录", "分类制作/企业宣传/缓存/制作锁", "分类制作/教育教学/隔离缓存/制作锁",
                  "分类制作/画中画/运行记录/生产锁", "分类制作/教育教学/练习资料",
                  "分类制作/企业宣传/素材", "分类制作/画中画/素材"]


def 指纹(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def 快照():
    def 遍历(p):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode):
            内容 = os.readlink(p)
        elif stat.S_ISREG(s.st_mode):
            内容 = 指纹(p)
        else:
            内容 = None
        yield str(p.relative_to(根)), [s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, 内容]
        if stat.S_ISDIR(s.st_mode):
            for child in sorted(p.iterdir()):
                if child.name not in {".git", "node_modules"}:
                    yield from 遍历(child)
    return {区域: dict(遍历(根/区域)) for 区域 in 保护区}


def 概况(快):
    def 目录摘要(表):
        return hashlib.sha256(json.dumps(表, sort_keys=True).encode()).hexdigest()
    return {n: {"条目": len(表), "摘要": 目录摘要(表),
                **({"任务": sorted(x for x in 表 if Path(x).parent == Path(n) and Path(x).name.startswith("任务"))}
                   if n in 任务区 else {})} for n, 表 in 快.items()}


def 比对(a, b):
    return sorted(k for n in a for k in a[n].keys() | b[n].keys() if a[n].get(k) != b[n].get(k))


def 证据(i):
    标题, 相对, 数 = 样本[i]
    d = 根/相对
    def 普通(p):
        if not p.is_file() or p.is_symlink() or p.resolve() != p or p.stat().st_size == 0:
            raise ValueError(str(p))
        return p
    def 读取(p):
        return json.loads(普通(p).read_text("utf-8"))
    交 = 读取(d/"交付.json")
    任务 = 读取(d/"任务.json")
    q = 交["质检"]
    if not (交["任务"] == d.name and 任务["主题"] == 标题 and 交["版本"] == 任务["版本"]
            and 任务["用途"] == "本人私用非商业评估" and 任务["发布"] is False
            and q["通过"] is True and q["检查"] and all(v is True for v in q["检查"].values())):
        raise ValueError("任务与交付信息不符")
    mp4 = 普通(d/交["成片"])
    if not mp4.is_relative_to(d) or mp4.name != "成片.mp4":
        raise ValueError("成片路径不合规")
    图 = 普通(根/"技术验证/定版八镜检查.jpg") if i == 0 else 普通(next(d.glob("*号质量评估师第1次/分镜总览.jpg")))
    sha = 指纹(mp4)
    if i >= 3:
        演练 = (读取(d/"01号总导演第1次/版本依据.json")["输入"] if i == 3 else
              任务 if i == 4 else 读取(d/"依据.json"))["演练"]
        if 演练 is not True or 读取(mp4.with_name("剪辑.json"))["成片摘要"] != sha:
            raise ValueError("内部演练标记或成片摘要不符")
    cmd = ["/opt/homebrew/bin/ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
           "-show_entries", "stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,sample_rate,duration",
           "-of", "json", str(mp4)]
    streams = json.loads(subprocess.check_output(cmd, timeout=20))["streams"]
    v, = [s for s in streams if s["codec_type"] == "video"]
    a, = [s for s in streams if s["codec_type"] == "audio"]
    if not (int(v["nb_frames"]) == 数 == q["帧数"] and v["codec_name"] == "h264" and
            [v["width"], v["height"], v["avg_frame_rate"]] == [1920,1080,"24/1"] and
            a["codec_name"] == "aac" and a["sample_rate"] == "48000"):
        raise ValueError("媒体参数不符")
    return {"主题": 标题, "版本": 交["版本"], "帧数": 数, "已有技术项数": len(q["检查"]),
            "成片": str(mp4.relative_to(根)), "交付": str((d/"交付.json").relative_to(根)),
            "抽帧": str(图.relative_to(根)), "成片摘要": sha, "抽帧摘要": 指纹(图),
            "内部演练": i >= 3, "媒体参数": streams, "探测命令": cmd}
