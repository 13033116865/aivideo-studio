"""从原页解析并交叉核验，独立于任何模型。"""
import json
import math
import re
from decimal import Decimal as D, ROUND_HALF_UP
from html.parser import HTMLParser
from 采集 import 地址
from 存档 import 快照, 指纹, 读取, 需

版本 = "c7a6989c5f8e5cc498d77edc0cc35626641d4c7ae9bcc8d55881d22737c8eabc"
星名 = dict(zip("水星 金星 地球 火星 木星 土星 天王星 海王星".split(),
               "Mercury Venus Earth Mars Jupiter Saturn Uranus Neptune".split(), strict=True))
列名 = {"半径": "Mean Radius", "公转周期": "Sidereal Orbital Period"}


def 原件(目录=快照 / "定版"):
    b = 读取(目录 / "清单.json")
    需(指纹(b) == 版本, "资料清单与锁定版本不符")
    记录 = json.loads(b)
    页 = {}
    for 名, 网址 in 地址.items():
        c = 读取(目录 / (名 + ".txt"))
        项 = 记录[名]
        需(项["网址"] == 网址 and len(c) == 项["字节"] and 指纹(c) == 项["摘要"],
          "资料来源、长度或摘要不符 " + 名)
        页[名] = c.decode("utf8")
    return 页


class 表格(HTMLParser):
    def __init__(self, 页):
        super().__init__()
        self.表 = []
        self.文本 = []
        self.单元 = None
        self.feed(页)
        self.close()
        self.正文 = " ".join(" ".join(self.文本).split())

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.表.append([])
        if tag == "tr":
            self.表[-1].append([])
        if tag in ("th", "td"):
            self.单元 = []

    def handle_data(self, data):
        self.文本.append(data)
        if self.单元 is not None:
            self.单元.append(data)

    def handle_endtag(self, tag):
        if tag in ("th", "td"):
            self.表[-1][-1].append(" ".join(" ".join(self.单元).split()))
            self.单元 = None


def 唯一(候选, 项):
    匹配 = [r for r in 候选 if r and r[0] == 项]
    需(len(匹配) == 1, "数据缺失或重复 " + 项)
    return 匹配[0]


def 表值(行, 表头, 单位行, 列, 单位, 引用=None):
    需(表头.count(列) == 1, "列名缺失或冲突 " + 列)
    i = 表头.index(列)
    需(单位行[i] == 单位, "单位不符 " + 列)
    m = re.fullmatch(r"(\d+(?:\.\d+)?) \[ ([A-Z*]) \](?: ±([\d.]+))?", 行[i])
    需(m and (not 引用 or m[2] == 引用) and D(m[1]) > 0, "数值或引用无效 " + 列)
    return D(m[1]), m[3]


def 提取(页):
    主, 时, 简, 注 = (表格(页[n]) for n in 地址)
    需("Planetary Physical Parameters" in 主.正文 and "Change Log 2019-Dec-12" in 主.正文
      and "Radius of a sphere with the equivalent volume of the planet" in 主.正文
      and "one complete orbit around the sun relative to fixed stars" in 主.正文,
      "主表定义或修订记录变化")
    需("Planetary Fact Sheet - Metric" in 简.正文 and "13 November 2026" in 简.正文
      and "diameter of the planet at the equator" in 注.正文
      and "tropical orbit period" in 注.正文, "辅助表口径不符")
    时间 = 时.表[0]
    年 = 唯一(时间, "Julian year")
    需(年[1:3] == ["y", "365.25 d"] and 唯一(时间, "day")[1:3] == ["d", "86400 s"],
      "儒略年或地球日定义变化")
    折算 = D(年[2].split()[0])
    表头, 单位行, *主体 = 主.表[0]
    需(表头[0] == "Planet" and len(主体) == 8 and len(单位行) == len(表头),
      "主表不完整")
    辅 = 简.表[0]
    资料 = {}
    for 中, 英 in 星名.items():
        行 = 唯一(主体, 英)
        需(len(行) == len(表头) and 辅[0].count(英.upper()) == 1, "主表或辅表结构异常")
        def 参照(字段):
            return D(唯一(辅, 字段)[辅[0].index(英.upper())].replace(",", ""))
        def 取(*参数):
            return 表值(行, 表头, 单位行, *参数)
        半, 误差 = 取(列名["半径"], "(km)", "D")
        赤, _ = 取("Equatorial Radius", "(km)", "D")
        周, _ = 取(列名["公转周期"], "(y)", "B")
        质, _ = 取("Mass", "(×10 24 kg)")
        密, _ = 取("Bulk Density", "(g cm -3 )")
        天 = 周 * 折算
        直径, 回归 = 参照("Diameter (km)"), 参照("Orbital Period (days)")
        # 内部一致性检查。密度本就依赖平均半径，不作第二个独立测量。
        推算 = math.cbrt(3 * float(质 / 密) * 1e12 / (4 * math.pi))
        需(误差 and 0 < D(误差) < 半 and 0 < 半 <= 赤 and abs(推算 / float(半) - 1) < .001,
          中 + "平均半径或密度不一致")
        需(直径 > 0 and abs(赤 * 2 / 直径 - 1) < D(".001"), 中 + "赤道尺度不符")
        需(回归 > 0 and abs(天 / 回归 - 1) < D(".01"), 中 + "周期数量级不符")
        资料[中] = dict(行名=英, 平均半径千米=str(半), 不确定度千米=误差, 赤道半径千米=str(赤),
                     恒星公转儒略年=str(周), 恒星公转天=str(天), 密度反算千米=round(推算, 4),
                     简表赤道直径千米=str(直径), 简表回归周期天=str(回归))
    需(len({x["平均半径千米"] for x in 资料.values()}) == 8 and
      [D(x["恒星公转天"]) for x in 资料.values()] ==
      sorted(set(D(x["恒星公转天"]) for x in 资料.values())), "行星数据重复或次序异常")
    return 资料


def 数字(x):
    return format(x.normalize(), "f")


def 研究(星球, 指标, 资料):
    需(指标 in 列名 and len(星球) == len(set(星球)) == 2 and all(s in 资料 for s in 星球),
      "没有足够的同口径资料")
    半 = 指标 == "半径"
    项 = "平均半径千米" if 半 else "恒星公转天"
    a, b = [D(资料[s][项]) for s in 星球]
    需(min(a, b) > 0 and a != b, "数值无效或无法判定大小")
    大, 小 = 星球 if a > b else 星球[::-1]
    if 半:
        需(abs(a-b) > sum(D(资料[s]["不确定度千米"]) for s in 星球), "不确定区间相交")
    比 = max(a, b) / min(a, b)
    return dict(星球=星球, 指标=指标, 单位="千米" if 半 else "天",
                数值=[float(a), float(b)], 精确十进制=[数字(a), 数字(b)],
                来源="NASA/JPL 行星物理参数表", 数据版本=版本,
                网址=地址, 列名=列名[指标], 引用="[D]" if 半 else "[B]",
                定义="同体积球的半径" if 半 else "相对恒星绕太阳一周，儒略年乘365.25换为地球日",
                取证={s: 资料[s] for s in 星球}, 较大=大, 较小=小,
                倍数算式=f"{数字(max(a,b))} ÷ {数字(min(a,b))}",
                约倍数=数字(比.quantize(D(".01"), rounding=ROUND_HALF_UP)))
