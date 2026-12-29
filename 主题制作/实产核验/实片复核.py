"""只读 PyYAML 既有实产，打印 JSON，不开启生产入口。"""
from pathlib import Path
from datetime import datetime
import json
import sys
import subprocess
import ast

此处 = Path(__file__).resolve().parent
根 = 此处.parents[1]
sys.path.insert(0, str(此处.parent))
from 回执 import 核对, 需, 读, 指纹
from 只读核验 import 可比内容, 项目, 基准


def 运行():
    开工 = 读(此处 / "开工核查.json")
    证 = 开工["预检"]
    原命令 = 开工["命令"]
    需(原命令 == ["/bin/zsh", "主题制作/运行.command", "--主题", "PyYAML"], "本次生产命令异常")
    退出 = 读(此处 / "正式退出.json")
    记 = 读(此处.parent / "记录/分发2026122701362130c2d341.json")
    行 = (此处 / "正式标准输出.log").read_text().splitlines()
    需(退出["退出码"] == 记["下游退出码"] == 0 and 记["依据"] == 证 and 记["状态"] == "技术核对通过",
      "分发记录或状态不符")
    结果 = 核对("PyYAML", "PyYAML", 证, 行)
    需(结果 == json.loads(行[-1]) and all(记[k] == v for k,v in 结果.items()), "成片与终端信息不一致")
    片 = 根 / 结果["成片"]
    d = 片.parent
    原区 = 根 / "开源研读/资料"
    from hashlib import sha256
    def 摘要(x):
        return sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    源 = 读(原区 / 证["快照"] / "资料.json")
    初 = 读(原区 / 基准["PyYAML"] / "资料.json")
    需(摘要(初) == 项目["PyYAML"][3] == 证["基准摘要"] and 摘要(源) == 证["快照摘要"]
      and 可比内容(初) == 可比内容(源), "离线归档不符")
    需((d / "许可全文.txt").read_text() == 源["文件"]["LICENSE"]["文本"], "许可不符")
    树 = ast.parse(源["文件"]["lib/yaml/__init__.py"]["文本"])
    定位 = []
    for 名, 位置, 调, 调行 in [("safe_load",117,"load",125),("load",74,"loader.get_single_data",81)]:
        函, = [n for n in 树.body if isinstance(n,ast.FunctionDef) and n.name == 名 and n.lineno == 位置]
        需(any(isinstance(n,ast.Call) and n.lineno == 调行 and ast.unparse(n.func) == 调 for n in ast.walk(函)), "调用位置不符")
        定位.append(dict(定义=名, 定义行=位置, 调用=调, 调用行=调行))
    字 = 读(d/"字幕.json")
    质 = 读(d/"验收/技术质检.json")
    srt = (d/"字幕.srt").read_text().strip().split("\n\n")
    需(len(字) == len(srt) == len(质["抽帧"]) == 6 and len(质["检查"]) == 18, "镜头或检查不完整")
    帧证 = []
    for i,(s,x,y) in enumerate(zip(srt, 字, 质["抽帧"], strict=True),1):
        需(s.splitlines()[-1] == x["text"] == y["预期字幕"] and x["startMs"] <= y["帧"]*1000/24 < x["endMs"]
          and y["截图"] == f"抽帧{i}.png", "字幕与抽帧记录不一致")
        帧证.append({**y,"SHA256":指纹(d/"验收"/y["截图"])})
    探测 = ["/opt/homebrew/bin/ffprobe","-v","error","-protocol_whitelist","file","-f","mov","-threads","1",
          "-count_frames","-show_entries","stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_frames,sample_rate,duration","-of","json",str(片)]
    媒体 = json.loads(subprocess.check_output(探测,timeout=75))["streams"]
    v, = [s for s in 媒体 if s["codec_type"] == "video"]
    a, = [s for s in 媒体 if s["codec_type"] == "audio"]
    需(len(媒体) == 2 and int(v["nb_read_frames"]) == 结果["帧数"] == 683 and v["codec_name"] == "h264"
      and (v["width"],v["height"],v["avg_frame_rate"],v["pix_fmt"]) == (1920,1080,"24/1","yuv420p")
      and a["codec_name"] == "aac" and a["sample_rate"] == "48000" and int(a["nb_read_frames"]) > 0
      and abs(float(a["duration"])-float(v["duration"])) < .05, "实片音视频参数不符")
    解码 = ["/opt/homebrew/bin/ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","file","-f","mov",
          "-threads","1","-i",str(片),"-map","0:v:0","-map","0:a:0","-f","null","-"]
    解 = subprocess.run(解码, capture_output=True, timeout=75, check=True)
    需(not 解.stderr and 指纹(片) == 结果["SHA256"], "解码异常或片源改动")
    变动 = [p for p,h in 开工["运行指纹"].items() if 指纹(根/p) != h]
    新增 = sorted(p.name for p in d.parent.glob("制作*") if p.name not in {x["作品"] for x in 开工["调用前作品"]})
    return dict(时间=datetime.now().astimezone().isoformat(timespec="seconds"),实产命令=原命令,实产开始=开工["时间"],
                实产结束=退出["时间"],实际消费=证,源码定位=定位,实产回执=结果,正式生产后新增制作目录=新增,
                字幕与抽帧=帧证,实测音视频=媒体,解码命令=解码,解码退出码=解.returncode,解码错误字节=len(解.stderr),
                复核时相对开工异动文件=变动,正式标准错误字节=(此处/"正式标准错误.log").stat().st_size,
                结论="原件、技术成绩、源码位置和解码通过，待本人完整视听，不含人工评分")


if __name__ == "__main__":
    print(json.dumps(运行(),ensure_ascii=False,indent=2))
