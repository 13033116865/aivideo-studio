"""对已封存的转写追加独立标注。此阶段无推理、无原记录写权限。"""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import fcntl
from html import escape
import json
from pathlib import Path
import re
import signal
import sys
import uuid

工具 = Path(__file__).resolve().parent
sys.path.insert(0, str(工具.parent / "程序"))
from 入口 import 核查, 限时, 超时
from 证据 import 正规, 项目, 根, 区, 需, 指纹, 读, 时间, 相对, 属性, 演练
from 比对 import 归一, 差异

输出 = 根 / "标注记录"
星名 = re.compile(r"水星|金星|地球|火星|木星|土星|天王星|海王星|冥王星|月球|太阳|今星")
量式 = re.compile(r"(?<![\d.])([0-9]+(?:\.[0-9]+)?)(千米|米|倍|小时|分钟|天|度|月)")
重点 = re.compile(r"今星|金星|海王星|天王星|地球|木星|水星|火星|土星|冥王星|月球|太[陽阳]|"
                r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?\s*(?:千米|米|倍|天|度|°|小时|分钟)|"
                r"[零一二两三四五六七八九十百千万点]+(?:千米|米|倍|天|度|小时|分钟)|"
                r"[Bb][ 0-9、]*[0-9]|[尺齿][子字][量亮]")


def 比较串(t):
    # 这两条补充规则只在分析副本生效，避免把“畫一個”推为“划一个”以及页码末位误报。
    原=t
    t=re.sub(r"畫(?=一[個个])","画",t)
    t=re.sub(r"(?<=[页頁叶葉][码碼马馬])([零一二三四五六七八九])(?=[，,。放]|$)",
             lambda m:str("零一二三四五六七八九".index(m[0])),t)
    a=归一(t)
    if 原!=t:
        a["变化"].insert(0,{"规则":"画一个的繁体字形、页码语境的数位（不替换同音字）","前":原,"后":t})
    return a


def 量值(s):
    def 转(m):
        n,u=m.groups()
        v=Decimal(n)
        if u=="千米":
            v*=1000
            u="米"
        return {"写法":m[0],"值":format(v,"f"),"单位":u}
    return [转(m) for m in 量式.finditer(s)]


def 单位等值(a,b):
    def 提取(s):
        return [(Decimal(q["值"]),q["单位"]) for q in 量值(s)]
    # 保留全句，只有数值和单位换算后完全相同，其他字符也全同才标等价。
    return (a!=b and bool(提取(a)) and 提取(a)==提取(b) and
            量式.sub("◇",a)==量式.sub("◇",b))


def 词位(词):
    # 直接在原文上取词范围，保留 Whisper 的原始字串和不规则空白。
    text="".join(w["原文"] for w in 词)
    每字=[w for w in 词 for _ in w["原文"]]
    return [{"原文":m[0],"起":每字[m.start()]["起"],"止":每字[m.end()-1]["止"]}
            for m in 重点.finditer(text)]


def 展开(分镜,镜起):
    return [{"原文":w["word"],"起":镜起+round(w["start"]*1000),"止":镜起+round(w["end"]*1000)}
            for s in 分镜["segments"] for w in s["words"]]


def 星球依据(x):
    n,=[n for n in x["指纹"] if n.startswith(("自主选题/","星球动画/测试数据/"))]
    路径=项目/n
    src=读(路径)
    b={"路径":n,"摘要":指纹(路径),"星球":src["星球"],"数值":src["数值"],"单位":src["单位"],"指标":src["指标"]}
    需(b["摘要"]==x["指纹"][n],"分镜摘要变化")
    if "研究摘要" in src:
        p=路径.with_name("研究.json")
        h=指纹(p)
        research=读(p)
        需(h==src["研究摘要"]==指纹(p) and all(src[k]==research[k] for k in ("星球","指标","单位","数值","约倍数")),"本地研究与分镜绑定失败")
        nums=list(map(Decimal,research["精确十进制"]))
        需(len(nums)==2 and all(v>0 for v in nums) and list(map(float,nums))==src["数值"],"分镜原始值异常")
        q=max(nums)/min(nums)
        b.update(研究=相对(p),研究摘要=h,原始十进制=research["精确十进制"],
                 比值=str(q),比值取两位=str(q.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)),
                 稿中约倍数=src["约倍数"],来源说明="只核本地记录和取整，无外网取证")
        if b["单位"]=="千米":
            b["约整千米"]=[str(v.quantize(Decimal(1),rounding=ROUND_HALF_UP)) for v in nums]
    return b,src["镜头"]


def 标一镜(p,r,镜稿):
    原={"口播参考":r["参考"],"外置字幕":r["实际字幕"]["字"],"整片":r["识别"]}
    位={"整片":词位(r["词证据"])}
    if r["复听"]:
        y=读(p/f'单镜复听{r["镜"]}.json')["原转写"]
        原["单镜"]=y["text"]
        位["单镜"]=词位(展开(y,r["起"]))
    if 镜稿:
        原.update(分镜口播=镜稿["口播"],分镜字幕=镜稿["字幕"])
    标={k:比较串(v) for k,v in 原.items()}
    串={k:v["结果"] for k,v in 标.items()}
    量={k:量值(v) for k,v in 串.items()}
    星={k:星名.findall(v) for k,v in 串.items()}
    参,整=串["口播参考"],串["整片"]
    说明=[]
    dif=差异(参,整)
    if 单位等值(参,整):
        说明.append("单位换算等值，转写字面不同，不能据此认定数字读错")
    elif dif and (标["口播参考"]["数字串"]!=标["整片"]["数字串"] or 量["口播参考"]!=量["整片"]):
        说明.append("数字或单位有差异，优先回听")
    if not dif and r["差异"]:
        说明.append("补充字形规则后相同")
    if "数字或单元格疑点" in r["疑点"] and 标["口播参考"]["数字串"]==标["整片"]["数字串"]:
        说明.append("数位相同，保留同音字差异")
    if "单镜" in 串 and 星["单镜"]!=星["口播参考"]:
        说明.append("单镜星名异写，核对上下文及读音")
    if 星["整片"]!=星["口播参考"]:
        说明.append("整片星名不符，回听")
    if 镜稿:
        if 镜稿["口播"]!=r["稿面口播"] or 镜稿["字幕"]!=r["设计字幕"]:
            说明.append("分镜与时间轴稿面不符")
        if 镜稿["字幕"]!=原["外置字幕"]:
            说明.append("分镜与外置字幕不符")
        if r["稿面口播"]!=原["口播参考"]:
            说明.append("实读设计与分镜口播不同")
    if dif and all(v.get("同音提示") for v in dif):
        说明.append("同音或近音，需回听发音")
    return {"镜":r["镜"],"镜界":[r["起"],r["止"]],"原文":原,"规范":标,"量值":量,"星名及疑似异写":星,
            "整片星名序列相同":星["口播参考"]==星["整片"],"原词定位":位,"整片字差":dif,
            "整片仅单位写法不同":单位等值(参,整),"波形起止":[r["波形"]["起"],r["波形"]["止"]],
            "字幕起止":[r["实际字幕"]["起"],r["实际字幕"]["止"]],
            **{k:r[k] for k in ("字幕减镜界毫秒","字幕减词界毫秒","字幕减声界毫秒")},
            "初筛提示":r["疑点"],"初筛说明":r["说明"],"复核说明":说明}


def 标片(d,z):
    p=d/z["专题"]
    x=读(p/"输入绑定.json")
    r=读(p/"逐镜.json")
    b,稿=(星球依据(x) if z["专题"]=="星球" else (None,[None]*z["镜数"]))
    行=[标一镜(p,m,g) for m,g in zip(r["镜头"],稿,strict=True)]
    if b and "原始十进制" in b:
        数表=[]
        for m,g in zip(行,稿,strict=True):
            if g["构图"] in ("单看甲","单看乙") and "约整千米" in b:
                i=int(g["构图"]=="单看乙")
                目标=b["约整千米"][i]+"千米"
            elif g["构图"]=="比值":
                目标=b["比值取两位"]+"倍"
            else:
                continue
            def 对值(q):
                return [(Decimal(a["值"]),a["单位"]) for a in q]
            数表.append({"镜":m["镜"],"本地计算约值":目标,
                           "按单位比较":{k:对值(量)==对值(量值(目标)) for k,量 in m["量值"].items()}})
        b["数值复算"]=数表
    日期={}
    if z["专题"]=="画中画":
        依据=读(项目/x["目录"]/"演练输入/依据.json")
        日期={k:依据[k] for k in ("生效日","截止日")}
    return {"演练日期":日期,**{k:z[k] for k in ("专题","任务","性质","实测成片","成片摘要","原转写摘要","正文","报告")},
            "星球依据":b,"镜头":行,"整片字差镜":[m["镜"] for m in 行 if m["整片字差"]],
            "仅单位写法镜":[m["镜"] for m in 行 if m["整片仅单位写法不同"]]}


def 时段(x):
    return "—" if x is None or None in x else f"{x[0]/1000:.3f}–{x[1]/1000:.3f}"


def 对(x):
    return "—" if not x else f"{x[0]:+}/{x[1]:+}"


def 名词(x):
    return "、".join(f'{t["原文"]} {时段([t["起"],t["止"]])}' for t in x) or "—"


def 说明文本(q):
    lines=["# 成片音轨逐镜标注","",f'源批次 `{q["源批次"]}` · [打开本机回听页](回听.html) · [结构化标注](标注.json)',"",
        "盲听完成后才作标注。单镜复听是同一模型对局部音轨再次识别，不能替代人工听审。以下时间均相对成片开头，词界为模型估计。原文保留于 JSON。",""]
    for t in q["条目"]:
        lines += [f'## {t["专题"]} · {t["性质"]}',"",f'[{t["任务"]}](../../../{t["实测成片"]}) · [逐镜初筛](../../../{t["报告"]}) · [证据](../../../{t["正文"]})',""]
        b=t["星球依据"]
        if b:
            lines+=[f'依据[分镜](../../../{b["路径"]})的{"、".join(b["星球"])}{b["指标"]}数据，单位为{b["单位"]}。']
            if "原始十进制" in b:
                lines+=[f'[本地研究](../../../{b["研究"]})记录的两个值为 {"、".join(b["原始十进制"])}。较大值除以较小值得 {b["比值"]}，取两位小数为 {b["比值取两位"]}。']
                for m in b["数值复算"]:
                    差=[k for k,v in m["按单位比较"].items() if not v]
                    lines.append(f'* 第 {m["镜"]} 镜约 {m["本地计算约值"]}。'+("需核对"+"、".join(差) if 差 else "各列换算后相同。"))
            lines.append("")
        lines+=["|镜|镜头秒|口播参考|实际 SRT|整片原文|单镜原文|追加说明|","|---:|---|---|---|---|---|---|"]
        for m in t["镜头"]:
            a=m["原文"]
            cols=[str(m["镜"]),时段(m["镜界"]),a["口播参考"],a["外置字幕"],a["整片"] or "空",a.get("单镜","未选"),"、".join(m["复核说明"]) or "—"]
            lines.append("|"+"|".join(s.replace("|","｜").replace("\n"," ") for s in cols)+"|")
        lines+=["","下表为模型原词范围，单位秒。最后三列是字幕开始及结束减各自边界，单位毫秒。负值表示字幕提前，正值表示滞后。","",
               "|镜|整片重点词|单镜重点词|减镜界|减词界|减声界|","|---:|---|---|---|---|---|"]
        for m in t["镜头"]:
            pos=m["原词定位"]
            lines.append(f'|{m["镜"]}|{名词(pos["整片"])}|{名词(pos.get("单镜",[]))}|{对(m["字幕减镜界毫秒"])}|{对(m["字幕减词界毫秒"])}|{对(m["字幕减声界毫秒"])}|')
        lines.append("")
    return "\n".join(lines)+"\n"


def 回听页(q):
    lines=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; media-src file:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>逐镜回听 · 本机私用</title>
<style>
body{max-width:1100px;margin:auto;padding:0 16px 6vh;background:#f6f4ef;color:#193734;font:16px/1.55 system-ui}
header{position:sticky;top:0;background:#f6f4ef;padding:10px 0;display:flex;align-items:center;gap:16px;border-bottom:1px solid #b8c9c4}
video{width:44%;max-height:34vh;background:#192d2c;border-radius:8px}h1,h2{font-size:1.25em}
p{margin:.35em 0}section{background:white;margin:12px 0;padding:16px;border-radius:10px}
button{cursor:pointer;background:#075c52;color:white;border:0;padding:9px 13px;border-radius:5px;font-size:1em}
small{color:#546766}strong{color:#7c4018}section.active{outline:2px solid #228979}
@media(max-width:620px){header{display:block}video{width:100%;max-height:24vh}h1{display:none}}
</style>
<header><video controls preload="none" playsinline></video><div><h1>逐镜回听</h1>
<p id="state" role="status">选一镜，直接播放本机原件。到镜尾暂停。</p>
<small>仅本人非商业私用 · 不记录人评 · 同模型两次识别可能不同</small></div></header>
<p>点击按钮前请调低音量。若浏览器限制本机视频，请按记录的起止秒在播放器中打开对应原件。</p>''']
    for t in q["条目"]:
        lines.append(f'<h2>{escape(t["专题"])} · {escape(t["性质"])}</h2><small>{escape(t["实测成片"])}</small>')
        许可=t["演练日期"]
        起,止=许可.get("生效日",""),许可.get("截止日","")
        if 许可:
            lines.append(f'<small>　内部演练有效期 {escape(起)} 至 {escape(止)}</small>')
        for m in t["镜头"]:
            a=m["原文"]
            文字=escape(t["专题"]+f' 第{m["镜"]}镜 · '+时段(m["镜界"])+" 秒")
            lines.append(f'<section><button data-from="{escape(起)}" data-to="{escape(止)}" data-file="../../../{escape(t["实测成片"])}" data-start="{m["镜界"][0]}" data-stop="{m["镜界"][1]}">{文字}</button>')
            for k in ("口播参考","外置字幕","整片","单镜"):
                if k in a:
                    lines.append(f'<p><small>{k}　</small>{escape(a[k]) or "空"}</p>')
            lines.append(f'<small>{escape(名词(m["原词定位"]["整片"]))}　字幕减声界 {对(m["字幕减声界毫秒"])} ms</small>')
            lines.append(f'<p><strong>{escape("、".join(m["复核说明"] or m["初筛提示"]))}</strong></p></section>')
    lines.append('''<script>
const player=document.querySelector("video"), state=document.querySelector("#state");
let turn=0,end=0;
function watch(id){
 if(turn!==id || player.paused)return;
 if(player.currentTime>=end){player.pause();return;}
 requestAnimationFrame(()=>watch(id));
}
for (const b of document.querySelectorAll("button")) b.onclick=()=>{
 const id=++turn; player.pause();
 const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Shanghai'}).format(new Date());
 if(b.dataset.to && (today<b.dataset.from || today>b.dataset.to)){
   player.removeAttribute("src");state.textContent="演练日期不符，停止播放。";return;
 }
 document.querySelector("section.active")?.classList.remove("active");b.parentElement.classList.add("active");
 const start=Number(b.dataset.start)/1000;end=Number(b.dataset.stop)/1000;
 state.textContent=b.textContent;
 function startShot(){
   if(id!==turn)return;
   player.currentTime=start;
   player.play().then(()=>watch(id)).catch(()=>{if(id===turn)state.textContent="请在本机播放器中按时码回听。";});
 }
 player.onerror=()=>state.textContent="请检查原件位置或在本机播放器中回听。";
 player.onloadedmetadata=null;
 if(player.getAttribute("src")===b.dataset.file && player.readyState>=1)startShot();
 else {player.onloadedmetadata=startShot;player.src=b.dataset.file;}
};
</script></html>''')
    return "\n".join(lines)


def 落地(d,name,x):
    需(正规(d,True).parent==输出,"标注写入范围异常")
    if not isinstance(x,str):
        x=json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2)+"\n"
    需(len(x.encode())<4*1024**2,"标注超限")
    with (d/name).open("x",encoding="utf-8") as f:
        f.write(x)


def 执行(n):
    需(not 演练 and 正规(输出,True),"仅允许实测分区")
    signal.signal(signal.SIGALRM,超时)
    限时(90)
    with 正规(根/"运行缓存/单路锁").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        verify=核查(n)
        d=区/n
        a=读(d/"汇总.json")
        z={**属性,"源批次":n,"核查":verify,"源封存摘要":指纹(d/"封存.json"),"时间":时间(),
           "标注程序":指纹(工具/"标注.py"),"入口摘要":指纹(根/"标注.command"),
           "时间单位":"相对成片起点的毫秒，字幕差为 SRT 减参考边界",
           "条目":[标片(d,v) for v in a["条目"]]}
        内容={"标注.json":z,"逐镜标注.md":说明文本(z),"回听.html":回听页(z)}
        需(指纹(d/"封存.json")==z["源封存摘要"],"源记录在标注期间变化")
        out=输出/(n+"标注"+uuid.uuid4().hex[:8])
        out.mkdir()
        for k,v in 内容.items():
            落地(out,k,v)
        meta={**属性,"位置":相对(out),"源批次":n,"文件":{k:指纹(out/k) for k in 内容},
              "镜数":sum(len(t["镜头"]) for t in z["条目"])}
        落地(out,"完成.json",meta)
        return meta


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="核查已封存的实测批次，另存本机标注和回听页")
    parser.add_argument("批次")
    try:
        m=执行(parser.parse_args().批次)
    except Exception as e:
        print(json.dumps({**属性,"错误":type(e).__name__+" "+str(e)[:260]},ensure_ascii=False))
        sys.exit(2)
    print(json.dumps(m,ensure_ascii=False,indent=2))
