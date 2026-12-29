"""限定输入、追加式输出、预算和稳定依赖。所有调用从隔离启动器进入。"""
import hashlib
import json
import os
import resource
import shutil
import stat
import sys
import time
from datetime import datetime
from pathlib import Path

程序 = Path(__file__).resolve().parent
本区 = 程序.parent
项目 = 本区.parent
用途 = "本人私用非商业评估"
权重 = dict(zip("叙事与脚本 视觉表现 镜头和剪辑 信息准确性 旁白和音频 字幕和排版 整体节奏".split(),
                (20, 20, 15, 15, 10, 10, 10)))
限制 = {"返工次数": 1, "每片秒": 160, "单命令秒": 75, "工具次数": 80, "单片字节": 24*2**20,
      "单次任务写入字节": 112*2**20, "逻辑读取字节": 2*2**30, "单区字节": 1024**3,
      "保留空间": 2*1024**3, "外部费用元": 0}


def 需(ok, msg):
    if not ok:
        raise ValueError(msg)


def 时间():
    return datetime.now().astimezone().isoformat()


def 验路(p, 目录=False):
    需(p.is_relative_to(项目) and ".." not in p.parts and p.resolve(strict=True) == p, "路径越界或跳转")
    st = p.lstat()
    需(stat.S_ISDIR(st.st_mode) if 目录 else stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "要求独立文件或目录")
    return p


def 指纹(p, 上限=24*2**20):
    需(验路(p).stat().st_size <= 上限, "文件越限 " + p.name)
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def 解析(s):
    def 唯一(对):
        需(len(dict(对)) == len(对), "重复 JSON 键")
        return dict(对)
    def 拒(_):
        raise ValueError("非法数值")
    return json.loads(s, object_pairs_hook=唯一, parse_constant=拒)


def 读(p, 上限=2**20):
    需(验路(p).stat().st_size <= 上限, "记录越限")
    return 解析(p.read_text(encoding="utf8"))


def 写(p, 内容):
    需(p.is_relative_to(区) and ".." not in p.parts, "禁止跨区写入")
    验路(p.parent, True)
    数据 = (json.dumps(内容, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
    需(len(数据) <= 2**20, "记录过大")
    with p.open("xb") as f:
        f.write(数据)
        f.flush()
        os.fsync(f.fileno())


def 新建(p):
    需(p.is_relative_to(区) and ".." not in p.parts, "禁止跨区建目录")
    验路(p.parent, True)
    p.mkdir()
    return 验路(p, True)


def 文件表(d, 跳过打包=False):
    个数 = 0
    def 走(p):
        nonlocal 个数
        for f in 验路(p, True).iterdir():
            个数 += 1
            需(个数 <= 8000 and len(f.relative_to(d).parts) <= 10, "文件数量或深度超限")
            需(not f.is_symlink(), "拒绝链接 " + f.name)
            if f.is_dir():
                if not (跳过打包 and f.name == "打包"):
                    yield from 走(f)
            else:
                yield 验路(f)
    return list(走(d))


def 容量(d):
    return sum(p.stat().st_size for p in 文件表(d))


class 预算:
    def __init__(self, d):
        self.d = d
        self.起 = time.monotonic()
        self.已读 = self.调用 = self.返工 = 0
        self.检查()

    def 检查(self, 读入=0, 写入=0):
        self.已读 += 读入
        余 = 限制["每片秒"] - (time.monotonic() - self.起)
        需(余 > 0, "耗时超限")
        需(self.已读 <= 限制["逻辑读取字节"], "读取超限")
        需(容量(self.d)+写入 <= 限制["单次任务写入字节"]-2**20, "任务写入超限")
        需(shutil.disk_usage(self.d).free >= 限制["保留空间"] + 写入, "磁盘余量不足")
        return min(余, 限制["单命令秒"])

    def 登记返工(self):
        需(self.返工 < 限制["返工次数"], "返工次数耗尽")
        self.检查(写入=限制["单片字节"])
        self.返工 += 1

    def 统计(self):
        return {"已用秒": round(time.monotonic()-self.起, 3), "工具次数": self.调用, "返工次数": self.返工,
                "逻辑读取字节": self.已读, "已写字节不含结案": 容量(self.d), "外部费用元": 0}


需(项目 == Path("/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室") and sys.flags.isolated and
  sys.dont_write_bytecode and os.getenv("评测区") in ("正式记录", "隔离演练"), "请用 zsh 质量评测/运行.command")
区 = 验路(本区 / os.environ["评测区"], True)
模拟 = 区.name == "隔离演练"
resource.setrlimit(resource.RLIMIT_FSIZE, (限制["单片字节"], 限制["单片字节"]))
固定 = {
    "质量评测/程序/原件基线.json": "c56f78fd0783542a7832ec5b3efc85421f942913daa80b1a780b74a8f36e2e18",
    "知识库/核对.py": "9b77a37bef36e6a001c2f9c3a26ab8d51c23eccded3eeace87a90c4e7b1f4332",
    "代码库/成片检查.py": "b97b987b2e6a107d35b3f66ed1ea016e2bb0d48fe71b79a5679d4c4756d66bb1",
    "代码库/生产角色.py": "5777f670276be2e88fa9f11b87bbdfea7fb8d56e10081f75fa2e9c311bd76728",
    "代码库/绘图.py": "789b1b95167f1743296f23c94c45736e5c61a1a98a873d954a5ffb072292ebb1",
    "代码库/技能装载.py": "ddbad9c7816d0c114050dd4d8e59610d63f50d6d4ca1d266a65d8807c77ef70f"
}
for 文件, 码 in 固定.items():
    需(指纹(项目 / 文件) == 码, "基线变更 " + 文件)
基线 = 读(程序 / "原件基线.json")
sys.path.extend([str(项目 / "知识库"), str(项目 / "代码库")])
