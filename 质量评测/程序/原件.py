"""只接受六项指定原件，独立核验两种任务协议，无全盘搜索或交付副本回退。"""
import fcntl
from contextlib import contextmanager
from datetime import date
from 边界 import 基线, 项目, 需, 读, 权重, 验路, 文件表, 指纹, 用途, 解析
import 核对

通用 = 核对.检查项 - {"事实与时间轴"}
专项 = {
    "月球": "事实与时间轴",
    "开源解说": "成片与证据 整帧旁白",
    "四季": "成片与证据 整帧旁白",
    "教育": "结果与小测 字幕文件逐句一致 成片摘要 章节跳转点 操作截图逐格一致 逐镜主体运动",
    "画中画": "采样数与画面一致 逐帧时间戳 布局无重叠 字幕逐条吻合 讲师窗口有运动 绿幕去除或原背景 补镜进出与还原 每镜重点字色",
    "企业": "字幕逐帧 片尾标志及原文逐帧 镜内运动 字幕原文与文件 实测音轨对齐 核权原文及镜头 演练声明"
}
性质 = {"教育": "内部教学演练，虚构练习数据", "画中画": "内部演练，非真人", "企业": "内部演练，虚构品牌"}


def 核查原检(k, q):
    需(q["通过"] is True and set(q["检查"]) == 通用 | set(专项[k].split()) and
      all(v is True for v in q["检查"].values()), "原任务质检未通过、矛盾或项目不完整")
    m = q["媒体统计"]
    需(-22 <= m["综合响度"] <= -13 and m["真峰"] < -.5 and max(m["静音秒"], default=0) < 1.65
      and m["黑场次数"] == m["冻结次数"] == 0 and q["音画差秒"] < .045 and q["包络相关"] > .87
      and q["平均变化"] > .08 and not any(q[n] for n in ("黑帧", "疑似闪帧", "字幕缺失帧")), "原质检数值异常")


def 画中画结果(d, 项):
    with 核对.只读库(d / "清单.sqlite") as db:
        需(db.execute("SELECT 指纹 FROM 规格").fetchall() == [(核对.摘要(项),)], "画中画规格不符")
        记录 = [list(x) for x in db.execute("SELECT * FROM 尝试 ORDER BY 序")]
        rows = db.execute("SELECT 角色,输入,目录,内容,文件 FROM 结果").fetchall()
    表 = {r[0]: r[1:] for r in rows}
    需(len(rows) == 11 and 表.keys() == 核对.协议.keys() and all(t[4] is not None for t in 记录), "画中画提交缺失")
    s, 位, 清 = {"输入": 项}, {}, {}
    for 角, (上游, 键) in 核对.协议.items():
        码, 名, 内容, 文件 = 表[角]
        序, _, 次, _, _, 状态 = next(r for r in reversed(记录) if r[1] == 角)
        需(状态 in ("成功", "提交后模拟中断") and 名 == f"{序:02}号{角}第{次}次", "画中画尝试不符")
        p = 位[键] = 验路(d / 名, True)
        清[键] = 核对.文件清单(p)
        需(清[键] == 解析(文件), "画中画产物清单不符")
        输入 = {n: s[n] for n in 上游.split()}
        需(码 == 核对.摘要([项, 输入, 角]) and 读(p / "交接.json") ==
          {"编号": d.name, "角色": 角, "输入": 输入, "输入指纹": 码, "输出字段": 键}, "画中画交接不符")
        s[键] = 读(p / (键 + ".json"))
        需(核对.摘要(s[键]) == 核对.摘要(解析(内容)), "画中画内容不符")
    return s, 位, 清, {}, 记录


def 核期(a):
    需(date.fromisoformat(a["生效日"]) <= date.today() <= date.fromisoformat(a["截止日"]), "画中画授权不在有效期")
    需(a["已核权"] is True and a["外发"] is False and a["商用"] is False and a["无未授权音乐"] is True
      and a["用途"] == 用途 and a["被授权方"] == "本人" and a["性质"] == "内部演练"
      and a["画面发布"] == a["声音发布"] == "禁止"
      and all(a[n+"使用"] == "仅本机剪辑合成" for n in "画面 声音 字幕".split()), "画中画凭证不符")


def 核权(k, d, s, 交):
    x, 素, 选, 研, 片 = (s[n] for n in ["输入", "素材", "选题", "研究", "剪辑"])
    需(x["用途"] == 用途 and x["发布"] is False and x["联网"] is False and 素["发布"] is False
      and 片["音乐"] is None and s["旁白"]["音乐"] is None and 素.get("音乐") is None
      and s["复盘"].get("人工评分") is None, "违反用途、配乐或评分限制")
    if k != "教育":
        需(素["外发"] is False and 片["范围"] == 用途, "素材外发或用途异常")
    if k == "画中画":
        base = d / "演练输入"
        单, a = 读(base / "清单.json"), 读(base / "依据.json")
        核期(a)
        需(x["演练"] is True and 交["状态"] == "内部演练，非真人" and 交["通过"] is True and 交["发布"] is False
          and 交["费用元"] == x["限额"]["付费元"] == 0 and 交["音乐"] is 交["人工总分"] is None
          and 指纹(base / "清单.json") == x["清单SHA256"] == 选["清单SHA256"] == 交["清单SHA256"]
          and 指纹(base / "依据.json") == 单["凭证SHA256"] and a["授权编号"] == x["授权编号"] == 研["授权编号"]
          and a["主题"] == x["主题"] and a["文件指纹"] == 研["来源"] ==
          {名: 指纹(base / 文件) for 名, 文件 in 单["文件"].items()}, "画中画授权链不匹配")
        return {"截止日": a["截止日"], "依据": str((base / "依据.json").relative_to(项目))}
    需(x["费用上限元"] == 交["耗费元"] == 0 and x["外部素材"] == [] and 交["状态"] == "内部技术验收通过，禁止外发"
      and 交["人工复核"] == {"待人工确认": list(权重), "权重": list(权重.values()), "人工总分": None, "自动发布": False},
      "原任务授权或人工状态不符")
    if k == "企业":
        r = 项目 / "分类制作/企业宣传"
        登记 = r / "素材/核权登记.json"
        a = 读(登记)[研["清单"]]
        需(指纹(登记) == 研["登记摘要"] and a == 研["核准"] == 素["依据"] and a["范围"] == 用途
          and 指纹(r / 研["清单"]) == a["清单摘要"] and a["性质"] == 素["性质"] == "内部演练"
          and 片["发布"] is False and 片["费用"] == 0 and 素["来源"] == 研["包"]["素材"]
          and all(指纹(r / t["文件"]) == t["摘要"] for t in 素["来源"] + a["证明"]), "企业核权登记异常")
    elif k == "教育":
        需(选["演练"] is True and 片["私用"] is True and 选["用途"] == 用途 and
          选["练习页指纹"] == 指纹(项目 / "分类制作/教育教学/练习资料/阅读练习.html"), "教学素材不匹配")
    elif k in ("开源解说", "四季"):
        r = 项目 / "跨主题验证"
        p = r / "验收资料" / (选["包"] + ".json")
        a = 读(r / "候选程序/核准依据.json")[选["包"]]
        需(指纹(p) == 选["资料摘要"] == 研["资料摘要"] and 研["授权"] == 读(p)["授权说明"]
          and 核对.摘要(研["授权"]) == a["授权"] and 用途 in 素["授权"], "资料授权不匹配")
    else:
        需(用途 in 素["声音"] and 研["资料"] == 读(项目 / "代码库/资料库.json")["来源"], "月球依据不符")
    return {"依据": "原任务与素材声明及对应本机资料，限本人私用"}


def 验证(k, d, 账):
    b = 基线[k]
    文件 = 文件表(d, True)
    大小 = sum(p.stat().st_size for p in 文件)
    需(大小 < 120*2**20 and len(文件) <= 250 and all(p.stat().st_size <= 24*2**20 for p in 文件), "任务输入超限")
    账.检查(3*大小 + sum(验路(项目 / n).stat().st_size for n in b["指纹"]))
    for n, 期望 in b["指纹"].items():
        需(指纹(项目 / n) == 期望, "原件或依据变动 " + n)
    x, j = 读(d / "任务.json"), 读(d / "交付.json")
    需(x["编号"] == d.name == j["任务"] and x["版本"] == j["版本"] == b["版本"], "任务或版本不符")
    s, 位, 清, _, 记录 = (画中画结果 if k == "画中画" else 核对.取结果)(d, x)
    q, 片 = s["质检"], s["剪辑"]
    核查原检(k, q)
    许可 = 核权(k, d, s, j)
    with 核对.只读库(d / "检查点.sqlite") as db:
        点 = db.execute("SELECT checkpoint_id FROM checkpoints WHERE thread_id=? ORDER BY checkpoint_id DESC LIMIT 1", (d.name,)).fetchone()
    需(点 and (k == "画中画" or 点[0] == j["检查点"]) and j["执行记录"] == 记录 and
      j["质检"] == q and j["复盘"] == s["复盘"], "交付和提交链不一致")
    电影, 母带 = 位["剪辑"] / "成片.mp4", 位["旁白"] / "旁白.wav"
    码 = 清["剪辑"]["成片.mp4"]
    需(电影 == d / j["成片"] == d / b["成片"] and 码 == 片.get("成片摘要", 码) == j.get("成片SHA256", 码)
      and 码 == b["指纹"][str(电影.relative_to(项目))] and 清["旁白"]["旁白.wav"] == b["指纹"][str(母带.relative_to(项目))]
      and q["帧数"] == 片["总帧"] <= 1440, "成片、母带或帧数不一致")
    轴 = 片["时间轴"]
    镜 = 轴["镜头"] if k == "企业" else 轴
    需(len(镜) == len(q["抽帧"]) and 0 < len(镜) <= 16, "镜数异常")
    证据 = {"专题": k, "任务": d.name, "生产版本": x["版本"], "主题": x["主题"], "原片性质": 性质.get(k, "内部样片"),
          "原片": str(电影.relative_to(项目)), "原片摘要": 码, "原质检": str((位["质检"]/"质检.json").relative_to(项目)),
          "原检查": q["检查"], "检查点": 点[0], "清单摘要": 核对.摘要(清), "核对文件数": sum(map(len, 清.values())),
          "本机用途核对": 许可, "原帧数": 片["总帧"], "原交付摘要": 指纹(d/"交付.json")}
    return 证据, 电影, 母带, 镜


@contextmanager
def 原件(k, 账):
    d = 验路(项目 / 基线[k]["目录"], True)
    with 验路(d / ("锁" if k == "画中画" else "任务锁")).open("rb") as 锁:
        fcntl.flock(锁, fcntl.LOCK_SH | fcntl.LOCK_NB)
        初 = 验证(k, d, 账)
        yield 初
        需(初 == 验证(k, d, 账), "执行期间原件变化")
