"""只读固定表。和接收主题的程序分离，禁止重定向、环境代理和用户 URL。"""
import re
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from 存档 import 此刻, 快照, 核路径, 指纹, 归档, 需

地址 = {
    "行星参数": "https://ssd.jpl.nasa.gov/planets/phys_par.html",
    "时间单位": "https://ssd.jpl.nasa.gov/astro_par.html",
    "公制简表": "https://nssdc.gsfc.nasa.gov/planetary/factsheet/",
    "简表说明": "https://nssdc.gsfc.nasa.gov/planetary/factsheet/planetfact_notes.html",
}


def 采集(目录):
    核路径(目录)
    需(not 目录.exists(), "已存在，保留原件")
    目录.mkdir()
    记录 = {}
    for 名, 网址 in 地址.items():
        请求 = ["/usr/bin/curl", "-q", "--proxy", "http://127.0.0.1:7897",
              "--proto", "=https", "--max-time", "15", "--max-filesize", "200000",
              "--retry", "1", "-fsS", "-D", "-", 网址]
        响应 = subprocess.run(请求, env={"LC_ALL": "C"}, stdout=subprocess.PIPE,
                            check=True, timeout=36).stdout
        响应 = 响应.rsplit(b"\r\n\r\nHTTP/", 1)[-1]
        首, 页 = 响应.split(b"\r\n\r\n", 1)
        首 = 首.decode("latin1")
        需(re.match(r"(?:HTTP/)?[0-9.]+ 200\b", 首) and
          (名 == "简表说明" or b"<table" in 页.lower()), "拒绝跳转或非表格")
        需(5000 < len(页) < 200000 and b"<html" in 页.lower(), "网页内容异常")
        元 = dict(re.findall(r"(?im)^(last-modified|etag|date|content-type): ([^\r\n]+)", 首.lower()))
        记录[名] = dict(网址=网址, 获取时间=此刻(), 字节=len(页), 摘要=指纹(页), 响应头=元)
        归档(目录 / (名 + ".txt"), 页)
        print(名, 记录[名], flush=True)
    归档(目录 / "清单.json", 记录)


if __name__ == "__main__":
    需(len(sys.argv) == 1, "不接收主题、网址或其他参数")
    from 取证 import 原件, 提取
    from 存档 import 读取
    目录 = 快照 / ("核对副本" + re.sub(r"\D", "", 此刻()))
    采集(目录)
    新 = 提取({n:读取(目录 / (n + ".txt")).decode("utf8") for n in 地址})
    需(新 == 提取(原件()), "新数值发生变化，保留副本，停止自动使用")
    print("数值与定版快照一致，未切换资料版本")
