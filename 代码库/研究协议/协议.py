"""任意主题自主研究的结构化输出协议与本机 LM Studio 封装。

仅限本人本机非商业私用。沿用自主选题链路的纪律：任务目录、结构校验、令牌限额、
先登记再推理、校验失败计入重试、最多两次请求、超量或用量不明即停、可恢复。
证据来源一律为模型自述，统一标注「模型自述、待核验」，不连接公开网络。
"""
import hashlib
import http.client
import json
import os
import re
import time
import uuid
from datetime import datetime
from pathlib import Path

家 = Path(__file__).resolve().parent
项目 = 家.parent.parent
默认任务根 = 项目 / "自主选题" / "验证记录" / "研究协议任务"

协议版 = 1
服务 = "http://127.0.0.1:1234/v1/chat/completions"
模型 = "qwen/qwen3.8-27b"
推理档位 = "none"
最大生成令牌 = 640
接口总令牌上限 = 4096
最大请求次数 = 2
响应字节上限 = 192000
最大主题字数 = 80
允许可信度 = ("高", "中", "低")
证据核验级别 = "模型自述、待核验"
字段 = ("主题", "要点列表", "证据列表", "事实冲突列表", "遗留问题列表")

# 与 调研资料/本机语言模型能力实测.md 实测通过的输出结构一致：
# 主题、要点、证据（来源与可信度高/中/低）、事实冲突、遗留问题。字段名全部为中文。
结构 = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "主题": {"type": "string", "minLength": 1, "maxLength": 200},
        "要点列表": {"type": "array", "minItems": 1, "maxItems": 30,
                 "items": {"type": "string", "minLength": 1, "maxLength": 500}},
        "证据列表": {"type": "array", "minItems": 1, "maxItems": 30,
                 "items": {"type": "object",
                           "properties": {
                               "来源": {"type": "string", "minLength": 1, "maxLength": 500},
                               "可信度": {"type": "string", "enum": list(允许可信度)},
                           },
                           "required": ["来源", "可信度"],
                           "additionalProperties": False}},
        "事实冲突列表": {"type": "array", "maxItems": 30,
                   "items": {"type": "string", "minLength": 1, "maxLength": 500}},
        "遗留问题列表": {"type": "array", "maxItems": 30,
                   "items": {"type": "string", "minLength": 1, "maxLength": 500}},
    },
    "required": list(字段),
    "additionalProperties": False,
}


def 需(成立, 原因):
    if not 成立:
        raise ValueError(原因)


def 此刻():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def 编码(数据):
    return (json.dumps(数据, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def 指纹(内容):
    return hashlib.sha256(内容).hexdigest()


def 核路径(路径, 界):
    界 = Path(界).resolve()
    路径 = Path(路径)
    需(界.resolve() == 界 and 路径.is_absolute() and 路径.is_relative_to(界)
       and 路径.resolve() == 路径 and ".." not in 路径.parts and not 路径.is_symlink(),
       "拒绝越界或符号链接")


def 读取(路径, 界, 上限=256000):
    核路径(路径, 界)
    需(路径.is_file() and 路径.stat().st_nlink == 1 and 0 < 路径.stat().st_size <= 上限,
       "缺失、链接或超限文件 " + 路径.name)
    return 路径.read_bytes()


def 读表(路径, 界):
    return json.loads(读取(路径, 界))


def 归档(路径, 内容, 界):
    核路径(路径.parent, 界)
    临时 = 路径.with_name("写入中" + uuid.uuid4().hex)
    with 临时.open("xb") as 文件:
        try:
            文件.write(内容 if isinstance(内容, bytes) else 编码(内容))
            文件.flush()
            os.fsync(文件.fileno())
            os.link(临时, 路径)
        finally:
            临时.unlink()


def 核对或写(路径, 内容, 界):
    if 路径.exists():
        需(读取(路径, 界) == 编码(内容), "已存证据与复算不一致 " + 路径.name)
    else:
        归档(路径, 内容, 界)


def 无重键(对):
    需(len(对) == len(dict(对)), "模型字段重复")
    return dict(对)


围栏 = re.compile(r"^\s*```(?:json|JSON)?\s*(.*?)\s*```\s*$", re.S)
嵌入围栏 = re.compile(r"```(?:json|JSON)?\s*(\{.*?\})\s*```", re.S)


def 修复JSON(文本):
    """修复式解析：剥 ```json 围栏、去外围文字、去尾随逗号；拒绝重复键。返回 (对象, 方式)。"""
    需(type(文本) is str and 0 < len(文本) <= 24000, "模型最终文本为空或超长")
    原 = 文本.strip()
    候选 = [(原, "直接")]
    m = 围栏.fullmatch(原) or 嵌入围栏.search(原)
    if m:
        候选.insert(0, (m[1].strip(), "剥JSON围栏"))
    起, 止 = 原.find("{"), 原.rfind("}")
    if 0 <= 起 < 止:
        候选.append((原[起:止 + 1].strip(), "去外围文字"))
    扩展 = []
    for 文, 方式 in 候选:
        扩展.append((文, 方式))
        修 = re.sub(r",\s*([}\]])", r"\1", 文)
        if 修 != 文:
            扩展.append((修, 方式 + "并去尾随逗号"))
    for 文, 方式 in 扩展:
        try:
            return json.loads(文, object_pairs_hook=无重键), 方式
        except ValueError as 错:
            if "重复" in str(错):
                raise ValueError("模型字段重复") from None
        except json.JSONDecodeError:
            continue
    raise ValueError("模型输出不是可修复的单个 JSON 对象")


def 校验资料(稿, 主题=None):
    """按中文字段协议严格校验研究资料；不合法即抛 ValueError。"""
    需(type(稿) is dict and set(稿) == set(字段), "研究资料字段缺失或多余")
    题 = 稿["主题"]
    需(type(题) is str and 1 <= len(题.strip()) <= 200, "主题不是有效字符串")
    if 主题 is not None:
        需(题.strip() == 主题, "主题与研究对象不符")
    for 键 in ("要点列表", "事实冲突列表", "遗留问题列表"):
        列 = 稿[键]
        需(type(列) is list and len(列) <= 30, 键 + "不是有效数组")
        if 键 == "要点列表":
            需(len(列) >= 1, "要点列表为空")
        for 项 in 列:
            需(type(项) is str and 1 <= len(项.strip()) <= 500, 键 + "含空项或超长项")
    证 = 稿["证据列表"]
    需(type(证) is list and 1 <= len(证) <= 30, "证据列表为空或超长")
    for 项 in 证:
        需(type(项) is dict and set(项) == {"来源", "可信度"}, "证据项字段缺失或多余")
        需(type(项["来源"]) is str and 1 <= len(项["来源"].strip()) <= 500, "证据来源无效")
        需(项["可信度"] in 允许可信度, "证据可信度不是高/中/低")
    需(len(编码(稿)) <= 32000, "研究资料体积超限")
    return 稿


def 构造请求(主题, 纠正=""):
    """只构造结构化请求；不含任何联网检索或工具调用。"""
    正文 = (
        f"研究对象：{主题}\n"
        "请输出一个中文 JSON 对象，严格包含且只包含以下五个字段：\n"
        "1. 主题：原样填写上面的研究对象字符串。\n"
        "2. 要点列表：3 至 8 条简明中文要点，每条为非空字符串。\n"
        "3. 证据列表：2 至 6 条，每条只含「来源」与「可信度」两个字段；"
        "「可信度」只能是「高」「中」「低」之一；「来源」填写模型自述的常见来源名称或常见资料描述，"
        "一律按「模型自述、待核验」级别处理，不要声称已联网核验。\n"
        "4. 事实冲突列表：不同说法或口径冲突；没有可填空数组。\n"
        "5. 遗留问题列表：仍需核验的问题；没有可填空数组。\n"
        "只返回该 JSON 对象，不要 Markdown 代码块、前后缀或推理过程。"
    )
    if 纠正:
        正文 = "上一轮输出未通过协议校验，请修正后重答。问题：" + 纠正[:300] + "\n" + 正文
    return {
        "model": 模型,
        "messages": [
            {"role": "system", "content":
             "你是本机研究资料整理助手。只输出一个符合要求的中文 JSON 对象，不要代码块或解释。"
             "证据来源为模型自述的常见来源，全部属于「模型自述、待核验」级别；"
             "不得声称已联网查证或已独立核验。"},
            {"role": "user", "content": 正文},
        ],
        "temperature": 0.3,
        "max_tokens": 最大生成令牌,
        "stream": False,
        # 该模型默认 xhigh 推理会耗尽 640 生成令牌且最终内容为空，故显式关闭推理。
        "reasoning_effort": 推理档位,
    }


def 本机(方法, 路径, 数据=None):
    # 无代理发现、无重定向、无鉴权、无工具调用。只对数字回环地址开连接。
    客 = http.client.HTTPConnection("127.0.0.1", 1234, timeout=120 if 数据 else 5)
    try:
        客.request(方法, 路径, 编码(数据) if 数据 is not None else None,
                   {"Content-Type": "application/json"})
        响应 = 客.getresponse()
        需(响应.status == 200, "本机接口 HTTP " + str(响应.status))
        b = 响应.read(响应字节上限 + 1)
        需(0 < len(b) <= 响应字节上限, "本机响应为空或超过限额")
        return json.loads(b)
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as 错:
        raise ValueError("本机接口不可用或响应无效 " + type(错).__name__) from None
    finally:
        客.close()


def 就绪(接口=本机):
    状态 = 接口("GET", "/api/v1/models")
    命中 = [m for m in 状态["models"]
            if m.get("key") == 模型
            and any(i.get("id") == 模型 for i in m.get("loaded_instances", []))]
    需(len(命中) == 1, "指定模型未加载，跳过；不会启动或下载模型")
    # /api/v1/models 的 allowed_options 用 off，而 /v1/chat/completions 用 none，两者等价（已实测）。
    档 = 命中[0].get("capabilities", {}).get("reasoning", {}).get("allowed_options", [])
    需(not 档 or 推理档位 in 档 or (推理档位 == "none" and "off" in 档),
       "指定模型不支持关闭推理，跳过")
    return {k: 命中[0].get(k) for k in ("key", "format", "quantization")}


def 单次推理(请求, 接口=本机):
    """单次 LM Studio 请求。严格只读取最终内容与用量，不留存隐藏推理或原始响应包。"""
    开始 = time.monotonic()
    响 = 接口("POST", "/v1/chat/completions", 请求)
    需(type(响) is dict and 响.get("model") == 模型, "返回模型不符")
    用 = 响.get("usage") if type(响.get("usage")) is dict else {}
    量 = {k: 用.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
    结果 = dict(模型=模型, 用量=量, 秒=round(time.monotonic() - 开始, 3))
    if not all(type(v) is int and v > 0 for v in 量.values()):
        return {**结果, "错误": "模型用量缺失或无效"}
    if 量["completion_tokens"] > 请求["max_tokens"] or 量["total_tokens"] > 接口总令牌上限:
        return {**结果, "错误": "模型令牌超限"}
    选 = (响.get("choices") or [None])[0]
    if type(选) is not dict:
        return {**结果, "错误": "模型响应缺少选项"}
    if 选.get("finish_reason") != "stop":
        return {**结果, "错误": "模型未正常结束或输出超限"}
    文 = (选.get("message") or {}).get("content")
    if type(文) is not str:
        return {**结果, "错误": "模型缺少最终回答"}
    return {**结果, "文本": 文}


def 停止留痕(目录, 原因, 界, 附加=None):
    路径 = 目录 / "停止.json"
    if not 路径.exists():
        归档(路径, dict(时间=此刻(), 协议版=协议版, 原因=原因, **(附加 or {})), 界)


def 有效用量(用):
    return (type(用) is dict
            and all(type(用.get(k)) is int and 用[k] > 0
                    for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
            and 用["completion_tokens"] <= 最大生成令牌
            and 用["total_tokens"] <= 接口总令牌上限)


def 编号(主题):
    return "任务" + hashlib.sha256(("研究协议\n" + str(协议版) + "\n" + 主题).encode()).hexdigest()[:16]


def 案(主题):
    return dict(主题=主题, 协议版=协议版, 服务=服务, 模型=模型, 推理档位=推理档位,
                最大生成令牌=最大生成令牌, 接口总令牌上限=接口总令牌上限,
                最大请求次数=最大请求次数, 证据核验级别=证据核验级别,
                联网核验=False, 用途="本人本机非商业私用")


def 研究(主题, 目录=None, 推理器=None, 接口=本机, 任务根=None):
    """对一个任意主题执行结构化研究，返回 (研究资料, 验收记录)。"""
    需(type(主题) is str, "主题须为字符串")
    主题 = 主题.strip(" 　")
    需(1 <= len(主题) <= 最大主题字数 and all(ord(c) >= 32 for c in 主题),
       "主题为空、含控制字符或超过 80 字")
    根 = Path(任务根 or 默认任务根).resolve()
    核路径(根, 项目)
    if 目录 is None:
        目录 = 根 / 编号(主题)
    else:
        目录 = Path(目录).resolve()
    核路径(目录, 根)
    目录.mkdir(parents=True, exist_ok=True)
    核路径(目录, 根)
    推理器 = 推理器 or (lambda 请求: 单次推理(请求, 接口))

    核对或写(目录 / "选题.json", 案(主题), 根)

    验收路径 = 目录 / "验收.json"
    if 验收路径.exists():
        旧 = 读表(验收路径, 根)
        需(旧["主题"] == 主题 and 旧["协议版"] == 协议版
           and 旧["证据核验级别"] == 证据核验级别 and not 旧["联网核验"],
           "已存验收记录与协议不符")
        for 名, 哈希 in 旧["文件"].items():
            需(指纹(读取(目录 / 名, 根)) == 哈希, "已验收文件缺失或改动 " + 名)
        return 读表(目录 / "研究资料.json", 根), 旧

    环境 = 就绪(接口)
    原因 = ""
    for i in range(1, 最大请求次数 + 1):
        入口, 回答, 驳回 = (目录 / f"请求第{i}次.json",
                       目录 / f"响应第{i}次.json",
                       目录 / f"驳回第{i}次.json")
        已有 = 入口.exists()
        if not 已有:
            需(not 回答.exists() and not 驳回.exists() and not 验收路径.exists(),
               "请求检查点缺失")
            请求 = 构造请求(主题, 原因)
            归档(入口, dict(时间=此刻(), 协议版=协议版,
                           方式="首次研究" if i == 1 else "纠错重答",
                           服务=服务, 本机已加载=环境, 请求=请求), 根)
            try:
                结果 = 推理器(请求)
                需(type(结果) is dict, "推理器结果无效")
                用 = 结果.get("用量")
            except (ValueError, OSError, KeyError, TypeError) as 错:
                原因 = str(错) if type(错) is ValueError else "模型响应结构错误"
                归档(回答, dict(时间=此刻(), 输入摘要=指纹(读取(入口, 根)),
                               模型=模型, 用量=None, 秒=None, 错误=原因), 根)
                停止留痕(目录, "本机接口或响应异常：" + 原因, 根, 附加={"停止于请求": i})
                raise ValueError("模型请求失败，已停止自动重试：" + 原因)
            基础 = dict(时间=此刻(), 输入摘要=指纹(读取(入口, 根)),
                        模型=结果.get("模型", 模型), 用量=用, 秒=结果.get("秒"))
            if not 有效用量(用):
                原因 = "模型用量缺失或令牌超限，停止"
                归档(回答, {**基础, "错误": 原因}, 根)
                停止留痕(目录, 原因, 根, 附加={"停止于请求": i})
                raise ValueError(原因)
            if "错误" in 结果:
                原因 = 结果["错误"]
                归档(回答, {**基础, "错误": 原因}, 根)
                停止留痕(目录, 原因, 根, 附加={"停止于请求": i})
                raise ValueError("模型请求失败或超限，停止自动重试：" + 原因)
            try:
                稿, 方式 = 修复JSON(结果["文本"])
                校验资料(稿, 主题)
            except (ValueError, KeyError, TypeError) as 错:
                原因 = str(错)
                归档(回答, {**基础, "错误": 原因}, 根)
                归档(驳回, dict(原因=原因, 摘要=指纹(读取(回答, 根))), 根)
                print(f"研究第{i}次未通过，{原因}", flush=True)
                continue
            归档(回答, {**基础, "输出": 稿, "解析方式": 方式}, 根)
        # 恢复以原始输入为准，绝不重发磁盘上读到的任何请求。
        需(回答.exists(), f"第{i}次请求已登记但结果未知，停止自动恢复，避免重复推理")
        存 = 读表(入口, 根)
        需(存["服务"] == 服务 and 存["请求"]["model"] == 模型
           and 存["本机已加载"]["key"] == 模型, "请求的服务或模型标记不符")
        if i > 1:
            前驳回 = 读表(目录 / f"驳回第{i - 1}次.json", 根)
            需(存["请求"] == 构造请求(主题, 前驳回["原因"]), "输入与上一轮驳回原因不符")
        else:
            需(存["请求"] == 构造请求(主题, ""), "输入与协议不符")
        回 = 读表(回答, 根)
        需(回["输入摘要"] == 指纹(读取(入口, 根)), "响应与请求摘要不符")
        if 驳回.exists():
            拒 = 读表(驳回, 根)
            需(拒["摘要"] == 指纹(读取(回答, 根)), "驳回证据变动")
            原因 = 拒["原因"]
            需(回.get("用量") and "超限" not in 原因 and "错误" not in 回,
               "上次请求用量未知或接口错误，已停止")
            continue
        if "错误" in 回:
            原因 = 回["错误"]
            停止留痕(目录, 原因, 根, 附加={"停止于请求": i})
            raise ValueError("模型请求失败或预算超限，停止自动重试：" + 原因)
        try:
            稿 = 校验资料(回["输出"], 主题)
        except (ValueError, KeyError, TypeError) as 错:
            原因 = str(错)
            停止留痕(目录, "已存响应校验失败：" + 原因, 根, 附加={"停止于请求": i})
            raise ValueError("已存响应校验失败，停止：" + 原因)
        break
    else:
        停止留痕(目录, "两次请求均未通过协议校验：" + 原因, 根, 附加={"停止于请求": 最大请求次数})
        raise ValueError("研究协议已达两次请求上限，未产出合格资料。最后一次问题为" + 原因)

    # 至此验收通过，直接核对已存响应。
    基础名单 = ["选题.json"] + sorted(p.name for p in 目录.glob("请求*.json")) \
        + sorted(p.name for p in 目录.glob("响应*.json")) \
        + sorted(p.name for p in 目录.glob("驳回*.json"))
    最终 = 读表(回答, 根)
    稿 = 校验资料(最终["输出"], 主题)
    核对或写(目录 / "研究资料.json", 稿, 根)
    名单 = 基础名单 + ["研究资料.json"]
    验收 = dict(时间=此刻(), 主题=主题, 协议版=协议版, 模型=模型, 服务=服务,
                证据核验级别=证据核验级别, 联网核验=False,
                证据逐条核验级别=[dict(来源=e["来源"], 可信度=e["可信度"], 核验级别=证据核验级别)
                              for e in 稿["证据列表"]],
                请求次数=i, 解析方式=最终["解析方式"], 用量=最终["用量"], 秒=最终["秒"],
                文件={n: 指纹(读取(目录 / n, 根)) for n in 名单})
    核对或写(验收路径, 验收, 根)
    return 稿, 验收
