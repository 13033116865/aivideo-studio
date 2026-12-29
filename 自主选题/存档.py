"""只在本目录写新件。文件关闭并同步后一次性链接发布，不替换原件。"""
import hashlib
import json
import os
import uuid
from datetime import datetime
from pathlib import Path

家 = Path(__file__).resolve().parent
根 = 家.parent
快照 = 家 / "资料快照"
任务区 = 家 / "制作任务"


def 需(成立, 原因):
    if not 成立:
        raise ValueError(原因)


def 此刻():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def 指纹(内容):
    return hashlib.sha256(内容).hexdigest()


def 编码(数据):
    return (json.dumps(数据, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def 核路径(路径, 界=家):
    需(路径.is_relative_to(界) and 路径.resolve() == 路径 and ".." not in 路径.parts,
      "拒绝越界或符号链接")


def 读取(路径, 上限=256000, 界=家):
    核路径(路径, 界)
    需(路径.is_file() and 路径.stat().st_nlink == 1 and 0 < 路径.stat().st_size <= 上限,
      "缺失、链接或超限文件 " + 路径.name)
    return 路径.read_bytes()


def 读表(路径):
    return json.loads(读取(路径))


def 归档(路径, 内容):
    核路径(路径)
    临时 = 路径.with_name("写入中" + uuid.uuid4().hex)
    with 临时.open("xb") as 文件:
        try:
            文件.write(内容 if isinstance(内容, bytes) else 编码(内容))
            文件.flush()
            os.fsync(文件.fileno())
            os.link(临时, 路径)
        finally:
            临时.unlink()


def 核对或写(路径, 内容):
    if 路径.exists():
        需(读取(路径) == 编码(内容), "已存证据与复算不一致 " + 路径.name)
    else:
        归档(路径, 内容)
