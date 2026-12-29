"""研究协议的离线单元测试。不调用本机模型、不联网、不改服务配置。"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import 协议 as 协

主题 = "为什么海水是咸的？"
正例 = {
    "主题": 主题,
    "要点列表": ["盐分主要来自陆地岩石风化，由河流带入海洋。",
               "水分蒸发而盐分留下，长期积累形成稳定盐度。"],
    "证据列表": [{"来源": "模型自述：海洋学基础教材中的水循环描述", "可信度": "高"},
               {"来源": "模型自述：地球化学常见综述", "可信度": "中"}],
    "事实冲突列表": ["不同资料对盐分移除主导机制的口径不一致。"],
    "遗留问题列表": [],
}
用量 = {"prompt_tokens": 118, "completion_tokens": 320, "total_tokens": 438}


def 假接口(模型已加载=True, 允许关闭推理=True):
    def 接口(方法, 路径, 数据=None):
        if 路径 == "/api/v1/models":
            能力 = {"allowed_options": ["off", "low", "medium", "xhigh", "on"]} if 允许关闭推理 else {"allowed_options": ["xhigh"]}
            return {"models": [{"key": 协.模型, "format": "mlx", "quantization": {"bits_per_weight": 4},
                                "capabilities": {"reasoning": 能力},
                                "loaded_instances": [{"id": 协.模型}] if 模型已加载 else []}]}
        raise AssertionError("离线测试不应发起推理请求")
    return 接口


def 假结果(文本, 用=None, 错误=None):
    return {"模型": 协.模型, "用量": 用量 if 用 is None else 用, "秒": 0.1,
            **({"文本": 文本} if 文本 is not None else {}),
            **({"错误": 错误} if 错误 else {})}


def 期望异常(函数, 关键字):
    try:
        函数()
    except ValueError as 错:
        return 关键字 in str(错), str(错)
    except Exception as 错:
        return False, type(错).__name__ + " " + str(错)
    return False, "未拦截"


def 用例正例校验():
    协.校验资料(正例, 主题)
    return True, "五字段齐全，证据含来源与高/中可信度"


def 用例剥围栏():
    文 = "```json\n" + json.dumps(正例, ensure_ascii=False) + "\n```"
    稿, 方式 = 协.修复JSON(文)
    协.校验资料(稿, 主题)
    return 方式 == "剥JSON围栏", "解析方式=" + 方式


def 用例去外围文字与尾逗号():
    文 = "研究资料如下：\n" + json.dumps(正例, ensure_ascii=False).replace("],", "],") \
        .replace('"遗留问题列表": []', '"遗留问题列表": [],') + "\n以上。"
    稿, 方式 = 协.修复JSON(文)
    协.校验资料(稿, 主题)
    return "去外围文字" in 方式 and "去尾随逗号" in 方式, "解析方式=" + 方式


def 用例重复键拒绝():
    文 = '{"主题":"甲","主题":"乙","要点列表":["a"],"证据列表":[],"事实冲突列表":[],"遗留问题列表":[]}'
    ok, 观察 = 期望异常(lambda: 协.修复JSON(文), "重复")
    return ok, 观察


def 用例可信度拒绝():
    坏 = json.loads(json.dumps(正例, ensure_ascii=False))
    坏["证据列表"][0]["可信度"] = "极高"
    ok, 观察 = 期望异常(lambda: 协.校验资料(坏, 主题), "可信度")
    return ok, 观察


def 用例字段缺失或多余():
    缺 = {k: v for k, v in 正例.items() if k != "遗留问题列表"}
    多 = {**正例, "备注": "额外字段"}
    a, 观察 = 期望异常(lambda: 协.校验资料(缺, 主题), "字段")
    b, _ = 期望异常(lambda: 协.校验资料(多, 主题), "字段")
    return a and b, 观察


def 用例空要点与主题不符():
    空 = {**正例, "要点列表": []}
    a, 观察 = 期望异常(lambda: 协.校验资料(空, 主题), "要点列表为空")
    b, _ = 期望异常(lambda: 协.校验资料(正例, "另一个主题"), "主题与研究对象不符")
    return a and b, 观察


def 用例令牌超限即停():
    响 = {"model": 协.模型, "usage": {"prompt_tokens": 100, "completion_tokens": 641, "total_tokens": 741},
          "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}
    结 = 协.单次推理(协.构造请求(主题), 接口=lambda 方法, 路径, 数据=None: 响)
    b = 协.单次推理(协.构造请求(主题), 接口=lambda 方法, 路径, 数据=None:
                  {**响, "usage": {"prompt_tokens": 100, "completion_tokens": 100, "total_tokens": 4097}})
    return "超限" in 结["错误"] and "超限" in b["错误"], 结["错误"] + "；" + b["错误"]


def 用例无用量即停():
    with tempfile.TemporaryDirectory(dir=协.项目 / "临时文件", prefix="研究协议测试") as d:
        根 = Path(d)
        次数 = []
        def 推理器(请求):
            次数.append(1)
            return 假结果(None, 用={}, 错误="模型用量缺失或无效")
        用例_接口 = 假接口()
        # 直接通过研究层检验无有效用量时的即停与留痕
        try:
            协.研究(主题, 目录=根 / "任务一", 推理器=推理器, 接口=用例_接口, 任务根=根)
        except ValueError as 错:
            通过 = "用量" in str(错) and len(次数) == 1 and (根 / "任务一" / "停止.json").is_file() \
                and (根 / "任务一" / "响应第1次.json").is_file()
            return 通过, str(错) + "；请求数=" + str(len(次数))
        return False, "未拦截"


def 用例两次上限与驳回留痕():
    with tempfile.TemporaryDirectory(dir=协.项目 / "临时文件", prefix="研究协议测试") as d:
        根 = Path(d)
        次数 = []
        def 推理器(请求):
            次数.append(1)
            return 假结果("{坏 JSON")
        ok, 观察 = 期望异常(lambda: 协.研究(主题, 目录=根 / "任务二", 推理器=推理器,
                                          接口=假接口(), 任务根=根), "两次请求上限")
        目录 = 根 / "任务二"
        通过 = (ok and len(次数) == 2 and (目录 / "驳回第1次.json").is_file()
                and (目录 / "驳回第2次.json").is_file() and (目录 / "停止.json").is_file())
        return 通过, 观察 + "；请求数=" + str(len(次数))


def 用例纠错重答成功():
    with tempfile.TemporaryDirectory(dir=协.项目 / "临时文件", prefix="研究协议测试") as d:
        根 = Path(d)
        文本 = json.dumps(正例, ensure_ascii=False)
        请求内容 = []
        def 推理器(请求):
            请求内容.append(请求["messages"][1]["content"])
            return 假结果("{未闭合" if len(请求内容) == 1 else "```json\n" + 文本 + "\n```")
        稿, 验 = 协.研究(主题, 目录=根 / "任务三", 推理器=推理器, 接口=假接口(), 任务根=根)
        纠错含原因 = "未通过协议校验" in 请求内容[1]
        标注 = all(x["核验级别"] == 协.证据核验级别 for x in 验["证据逐条核验级别"])
        通过 = (稿 == 正例 and 验["请求次数"] == 2 and 验["解析方式"] == "剥JSON围栏"
                and not 验["联网核验"] and 纠错含原因 and 标注 and not (根 / "任务三" / "停止.json").exists())
        return 通过, "请求次数=" + str(验["请求次数"]) + "；解析=" + 验["解析方式"]


def 用例首轮围栏一次通过():
    with tempfile.TemporaryDirectory(dir=协.项目 / "临时文件", prefix="研究协议测试") as d:
        根 = Path(d)
        次数 = []
        def 推理器(请求):
            次数.append(1)
            return 假结果("```json\n" + json.dumps(正例, ensure_ascii=False) + "\n```")
        稿, 验 = 协.研究(主题, 目录=根 / "任务四", 推理器=推理器, 接口=假接口(), 任务根=根)
        return (len(次数) == 1 and 验["请求次数"] == 1 and 验["解析方式"] == "剥JSON围栏"
                and 验["证据核验级别"] == 协.证据核验级别), "解析=" + 验["解析方式"]


def 用例恢复不重复请求():
    with tempfile.TemporaryDirectory(dir=协.项目 / "临时文件", prefix="研究协议测试") as d:
        根 = Path(d)
        def 推理器(请求):
            return 假结果(json.dumps(正例, ensure_ascii=False))
        协.研究(主题, 目录=根 / "任务五", 推理器=推理器, 接口=假接口(), 任务根=根)
        def 禁请求(请求):
            raise AssertionError("恢复时不得重复调用模型")
        稿, 验 = 协.研究(主题, 目录=根 / "任务五", 推理器=禁请求, 接口=假接口(), 任务根=根)
        return 稿 == 正例 and 验["请求次数"] == 1, "已验收任务复用，不调用模型"


def 用例请求登记但响应缺失停止():
    with tempfile.TemporaryDirectory(dir=协.项目 / "临时文件", prefix="研究协议测试") as d:
        根 = Path(d)
        目录 = 根 / "任务六"
        目录.mkdir()
        协.核对或写(目录 / "选题.json", 协.案(主题), 根)
        协.归档(目录 / "请求第1次.json",
                {"时间": 协.此刻(), "协议版": 协.协议版, "方式": "首次研究",
                 "服务": 协.服务, "本机已加载": {"key": 协.模型}, "请求": 协.构造请求(主题, "")}, 根)
        def 禁请求(请求):
            raise AssertionError("响应未知时不得重发请求")
        ok, 观察 = 期望异常(lambda: 协.研究(主题, 目录=目录, 推理器=禁请求,
                                          接口=假接口(), 任务根=根), "结果未知")
        return ok, 观察


def 用例模型未加载跳过():
    ok, 观察 = 期望异常(lambda: 协.就绪(假接口(模型已加载=False)), "未加载")
    档, _ = 期望异常(lambda: 协.就绪(假接口(允许关闭推理=False)), "不支持关闭推理")
    return ok and 档, 观察


def 用例关闭推理参数():
    请求 = 协.构造请求(主题)
    return (请求["max_tokens"] == 640 and 请求["reasoning_effort"] == "none"
            and 请求["stream"] is False and "tools" not in 请求), \
        "max_tokens=640, reasoning_effort=none, 无工具调用"


用例表 = [
    ("协议正例校验", 用例正例校验),
    ("剥 ```json 围栏修复", 用例剥围栏),
    ("去外围文字与尾随逗号修复", 用例去外围文字与尾逗号),
    ("重复键拒绝", 用例重复键拒绝),
    ("可信度枚举拒绝", 用例可信度拒绝),
    ("字段缺失或多余拒绝", 用例字段缺失或多余),
    ("空要点与主题不符拒绝", 用例空要点与主题不符),
    ("生成 640 与总量 4096 超限即停", 用例令牌超限即停),
    ("无用量即停且留痕", 用例无用量即停),
    ("校验失败计入重试且两次上限", 用例两次上限与驳回留痕),
    ("纠错重答成功并标注核验级别", 用例纠错重答成功),
    ("首轮围栏一次通过", 用例首轮围栏一次通过),
    ("已验收恢复不重复请求", 用例恢复不重复请求),
    ("请求已登记但响应缺失停止", 用例请求登记但响应缺失停止),
    ("模型未加载与不支持档位跳过", 用例模型未加载跳过),
    ("请求参数与限额一致性", 用例关闭推理参数),
]


def 主():
    通过 = 0
    print("# 研究协议离线单元测试", flush=True)
    for 名称, 函数 in 用例表:
        try:
            合格, 观察 = 函数()
        except Exception as 错:
            合格, 观察 = False, type(错).__name__ + " " + str(错)
        通过 += int(合格)
        print(("通过  " if 合格 else "失败  ") + 名称 + "｜" + 观察, flush=True)
    print(f"{通过}/{len(用例表)} 通过", flush=True)
    return int(通过 != len(用例表))


if __name__ == "__main__":
    sys.exit(主())
