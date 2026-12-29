"""仅两份指定作品。复用原批处理、核查和标注，适配只在本进程生效。"""
import sys, json, fcntl, signal, re
from pathlib import Path
此处=Path(__file__).resolve().parent
sys.path[:0]=[str(此处.parents[1]/n) for n in ("程序","标注工具")]
import 入口, 标注
from 证据 import 正规, 需, 读, 指纹, 对源, 根, 项目, 区, 相对, 解码, 读稿, 属性, 摘要, 演练

作品={
    "方图":("制作202612270130400b9e1274","python-pillow/Pillow","MIT-CMU",1202,9,
          "fdc235dd7a2bf4383c9df11aefb5d3eea477da6902ae02117f60cb33bdca1581"),
    "调用":("制作202612270136226bea8572","yaml/pyyaml","MIT",683,6,
          "08f2c15f131c3ed98534b905c18486ac615fbfb5267cf8f609a394a04df87355")
}
质检项=set("流与编码 分辨率与帧率 完整解码计数 声画时长 黑场 突闪筛查 动态画面 字幕时码 字幕区域有字 抽取镜头 静音 响度 真峰 旁白对齐 实截与全部素材 脚本与来源 字幕文件 版面测量".split())

def 获取(k,任务):
    需(k in 作品 and 作品[k][0]==任务,"仅限指定的两份开源作品")
    _,仓库,许可,帧,镜,交付码=作品[k]
    d=正规(项目/"开源研读/作品"/任务,True)
    文件=["交付.json","成片.mp4","验收/技术质检.json","时间轴.json","脚本.json","字幕.json","字幕.srt",
        "研究.json","许可全文.txt","编码依据.json","实验依据.json","标准输出.txt"]
    if k=="方图": 文件.append("返工依据.json")
    hashes={相对(d/f):指纹(d/f) for f in 文件}
    a,q,t,s,c,u,e=[读(d/f) for f in ("交付.json","验收/技术质检.json","时间轴.json","脚本.json","字幕.json","研究.json","实验依据.json")]
    需(hashes[相对(d/"交付.json")]==交付码 and a["作品"]==任务 and a["视频"]=="成片.mp4" and
       a["字幕"]=="字幕.srt" and a["技术证据"]=="验收/技术质检.json" and a["用途"]==属性["用途"] and
       a["人工评分"] is None and a["视频摘要"]==q["成片摘要"]==hashes[相对(d/"成片.mp4")],"来源身份或成片摘要不符")
    需(a["技术通过"] is q["通过"] is True and 质检项==set(q["检查"]) and all(b is True for b in q["检查"].values())
       and q["帧数"]==t["总帧"]==帧 and len(q["抽帧"])==len(t["镜头"])==len(s["镜头"])==镜,"原质检未通过或镜数不符")
    需(a["快照"]==t["快照"] and a["来源摘要"]==u["快照摘要"] and u["仓库"]==t["项目"]==仓库
       and u["提交"][:10]==t["提交"] and u["许可"]==t["许可"]==许可 and u["路径"]==t["路径"]
       and e["标准输出摘要"]==hashes[相对(d/"标准输出.txt")],"快照或实验依据不符")
    需(t["题目"]==s["标题"] and c==[m["字幕"] for m in t["镜头"]] and
       all(x["口播"]==y["口播"] and x["字幕"]==y["字幕"]["text"]==z["预期字幕"]
           for x,y,z in zip(s["镜头"],t["镜头"],q["抽帧"],strict=True)),"口播、字幕或抽帧依据不一致")
    if k=="方图":
        baseline=读(项目/"本轮看片/定版清单.json")["开源解说"]
        需(baseline["编号"]==任务 and baseline["成片摘要"]==a["视频摘要"] and baseline["交付摘要"]==交付码
           and all(hashes[相对(d/n)]==h for n,h in baseline["证据"].items()),"与方图定版不一致")
    else:
        baseline=读(项目/"主题制作/记录/分发2026122701362130c2d341.json")
        需(baseline["成片"]==相对(d/"成片.mp4") and baseline["SHA256"]==a["视频摘要"]
           and baseline["依据"]["提交"]==u["提交"] and baseline["下游退出码"]==0 and baseline["技术通过项数"]==18,"与调用片正式回执不符")
    b={"任务":任务,"成片":相对(d/"成片.mp4"),"目录":相对(d),"版本":u["提交"],"性质":仓库+" · "+s["标题"],
       "指纹":hashes,"许可":许可,"来源摘要":a["来源摘要"],"技术通过项数":len(q["检查"])}
    对源(b)
    return b

def 主程序(op,key):
    需(not 演练 and sys.flags.isolated and sys.dont_write_bytecode and 此处==根/"三片续核/程序","仅限实测隔离入口")
    # 每次核查都重新计算父版本与扩展指纹，不改变旧程序及旧封存版本。
    入口.版本=摘要((入口.版本+指纹(此处/"开源片.py")+指纹(此处/"开源片.command")).encode())
    入口.获取=获取
    signal.signal(signal.SIGALRM,入口.超时)
    signal.signal(signal.SIGTERM,入口.超时)
    入口.限时(420)
    if op in ("标注","核查"):
        需(re.fullmatch(r"批次[0-9]{14}[0-9a-f]{10}",key),"批号格式无效")
        计划=读(区/key/"计划.json")["计划"]
        需(计划 in ([[k,v[0]]] for k,v in 作品.items()),"非开源片续核批次")
        if op=="标注": return 标注.执行(key)
    with 正规(根/"运行缓存/单路锁").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if op=="核查": return 入口.核查(key)
        需(op in ("预检","识别") and key in 作品,"指定方图或调用")
        task=作品[key][0]
        b=获取(key,task)
        if op=="预检":
            raw,m=解码(项目/b["成片"])
            shots,subs=读稿(b,m["帧数"])
            对源(b)
            return {"任务":task,"实测解码秒":m["解码秒"],"镜数":len(shots),"字幕数":len(subs),
                    "音频摘要":m["音频摘要"],"技术通过项数":b["技术通过项数"],"推理":False}
        for p in 区.glob("批次*/计划.json"):
            if any(task==item[1] for item in 读(p)["计划"]):
                需(not (p.parent/key/"原转写.json").exists() and not (p.parent/"封存.json").exists(),
                  "已有原转写或封存，禁止重复推理 "+p.parent.name)
        return 入口.批处理([(key,task)])

if __name__=="__main__":
    try:
        print(json.dumps(主程序(*sys.argv[1:]),ensure_ascii=False,allow_nan=False,indent=2))
    except Exception as ex:
        print(json.dumps({"阻断":str(ex)[:300],"异常":type(ex).__name__},ensure_ascii=False))
        sys.exit(2)
