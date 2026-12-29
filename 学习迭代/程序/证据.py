from 公用 import *
from 版本 import 核版本
from fractions import Fraction
import 原件 as 复核
import 技能装载

def 核交付(号,项,q,复,记录,终,片名,点):
    需(终["任务"]==号 and 终["成片"]==片名 and 终["版本"]==项["版本"] and 终["执行记录"]==记录 and
       摘要(终['质检'])==摘要(q) and 摘要(终['复盘'])==摘要(复),"交付与提交链矛盾")
    需(终.get("模拟",False) is False and 终.get('人工总分') is None and 终.get('人工复核',{}).get('人工总分') is None,"原交付含未核准内嵌评分")
    if "演练" not in 项:需(终["检查点"]==点,"交付绑定检查点错误")

def 核终态(a,d,s,位,记录,点):
    q=s['质检'];题=a["专题"];项=s["输入"];复=s['复盘'];检=q["检查"]
    需(检.keys()==复核.通用|set(复核.专项[题].split()) and all(type(x)==bool for x in 检.values()) and q['通过'] is all(检.values()),"质检不完整或冲突")
    问题=[k for k,v in 检.items() if not v]
    需(复.get("人工评分") is None and not any(复.get(k) for k in ['更新知识库','更新稳定技能','更改共享配置','稳定技能自动更新','发布']),"不接纳评分或规则变更")
    if 题 in ("月球","四季","开源解说"):
        需(复["版本"]==项["版本"] and 复['问题']==问题 and 读(位['复盘']/'候选经验.json')==复 and 复['稳定技能自动更新'] is False,"原复盘不一致")
    elif 题=='教育':需(复["通过"] is q['通过'] and 复["未通过"]==问题 and 复['更新知识库'] is False,"教学未通过项冲突")
    elif 题=='企业':需(复["通过"] is True and not 复["待修"],"企业复盘冲突")
    else:需(复['技术通过'] is True and not 复["需复查"],"画中画复盘冲突")
    终=读(d/a['终件']);交=d/'交付.json';电影=位["剪辑"]/'成片.mp4'
    if q["通过"]:
        需(a['终件']==交.name,"通过缺少交付")
        复核.核查原检(题,q)
        核交付(d.name,项,q,复,记录,终,str(电影.relative_to(d)),点)
        if d.name=="任务649264839e9b4164b3caa27fffb51dc8":
            # 首个技术通过版的交付协议无人工复核块，按历史库原校验器回读，禁止补造字段。
            中=旧.证据(d)
            需("人工复核" not in 终 and 中["分类"]=="技术通过待人工" and 中["生产版本"]==项["版本"]
              and 中["成片摘要"]==指纹(电影) and 项["用途"] in s["素材"]["声音"],"历史月球记录不符")
            授权={"依据":"旧库原始证据函数及系统声音声明，旧交付无人工复核字段"}
        else:授权=复核.核权(题,d,s,终)
        if 题=='画中画':需(终["成片SHA256"]==指纹(电影),"画中画交付指纹不符")
        类='技术通过待人工'
    else:
        需(not os.path.lexists(交) and d/a['终件']==max(d.glob('失败记录*.json')),"失败与交付冲突")
        需(终["恢复编号"]==d.name and 终["记录"]==记录 and 终["错误"]=="成片检查未通过 "+str(检),"最终质检失败依据不成立")
        需(题 in ("月球","开源解说","四季","教育") and 项["费用上限元"]==0 and 项["外部素材"]==[] and s["旁白"]["音乐"] is None,"失败材料超范围")
        选=s['选题']
        if 题=='教育':
            需(选['演练'] is True and 选["练习页指纹"]==指纹(项目/"分类制作/教育教学/练习资料/阅读练习.html"),"演练未核权")
        elif 题=='月球':
            需(s["素材"]["外发"] is False and s["研究"]["资料"]==读(项目/"代码库/资料库.json")["来源"],"原科普资料不匹配")
        else:
            需(选["包"] in ("开源项目","四季科普"),"未知资料")
            源=项目/"跨主题验证/验收资料"/(选['包']+".json")
            需(s["素材"]["外发"] is False and 指纹(源)==选["资料摘要"]==s["研究"]["资料摘要"] and 读(源)["授权说明"]==s["研究"]["授权"],"跨主题授权变化")
        授权={"依据":"原始内部样片的制作声明及对应资料，仅复核历史失败"}
        类="真实失败"
    return 类,授权,问题

def 核片(位,s,清):
    片=s['剪辑'];q=s['质检'];v=位['剪辑']/'成片.mp4';bp=位["质检"]
    参数=读(bp/"媒体参数.json")
    影,=[t for t in 参数["streams"] if t["codec_type"]=="video"]
    声,=[t for t in 参数["streams"] if t["codec_type"]=="audio"]
    需(int(参数['format']['size'])==v.stat().st_size and 片.get("成片摘要",清["剪辑"]["成片.mp4"])==清["剪辑"]["成片.mp4"],"成片原件不符")
    需(影["codec_name"]=="h264" and 声["codec_name"]=="aac" and 声["sample_rate"]=="48000" and
       (影["width"],影["height"])==(1920,1080) and Fraction(影["avg_frame_rate"])==24,"不支持的流参数")
    帧=q['帧数'];差=abs(float(影['duration'])-float(声['duration']))
    需(帧==int(影["nb_read_frames"])==片["总帧"] and 0<帧<=1440 and
       abs(float(影['duration'])-帧/24)<.00001 and abs(q['秒数']-帧/24)<.00001 and
       abs(q['音画差秒']-差)<.00001 and q['检查']['声画时长'] is (差<.045),"帧或声画差不符")
    轴=读(位['剪辑']/'时间轴.json')
    需(轴["镜头"]==(片["时间轴"] if isinstance(片["时间轴"],list) else 片["时间轴"]["镜头"]),"时间轴与清单不符")
    镜=[];进度=0
    for i,m in enumerate(轴["镜头"]):
        需(m['序']==i and type(m['帧数'])==int and m["首帧"]==进度 and m["帧数"]>0,"镜号或帧区间冲突")
        镜.append({"镜":i+1,"起":进度,"止":进度+m['帧数'],"标记":str(m.get("标题") or m.get("构图") or m.get("类型") or '镜头'+str(i+1))[:42]})
        进度+=m['帧数']
    需(进度==帧 and 0<len(镜)==len(q['抽帧'])<=16,"镜数和总帧不符")
    log=文件(bp/"完整解码.log")
    需(log.stat().st_size<2**20,"日志过大")
    日志=log.read_text(errors="replace")
    行=[{"行":i,"日志":z.split("lavfi.freezedetect.")[-1]} for i,z in enumerate(日志.splitlines(),1) if "lavfi.freezedetect." in z]
    冻=q["媒体统计"]["冻结次数"]
    需(sum("freeze_start:" in t["日志"] for t in 行)==冻 and q['检查']['动态画面'] is (冻==0 and q['平均变化']>.08),"冻结告警与质检冲突")
    return 镜,行

def 人工分类(号,版,码,类):
    x=人工评价.归类({"分类":类,"任务":号,"生产版本":版,"成片摘要":码,"人工评价":None},项目/'知识库')
    评=x["人工评价"]
    if not 评:return 类,None
    return x['分类'],{"总分":评['书面评价']['总分'],"评价摘要":评["评价摘要"],"核准摘要":评["核准摘要"]}

def 一条(a):
    d=目录(a);题=a['专题'];号=d.name;画=题=="画中画"
    with 文件(d/("锁" if 画 else "任务锁")).open("rb") as 锁:
        fcntl.flock(锁,fcntl.LOCK_SH|fcntl.LOCK_NB)
        核原(a)
        项=读(d/"任务.json")
        需(项["编号"]==号 and 项["版本"]==a["生产版本"] and 项["用途"]=="本人私用非商业评估" and 项["联网"] is 项["发布"] is False,"任务身份或许可异常")
        b=复核.基线[题]
        代表=相对(d)==b["目录"]
        if 代表:
            需(b["版本"]==项["版本"],"第四阶段原件版本变化")
            for n,h in b["指纹"].items():核码(范围(项目,n),h)
        if 画:
            需(项["演练"] is True and 读(d/"演练输入/依据.json")["人物主体"]=="原创图形小狐老师（无真人）","拒绝个人素材")
        s,位,清,技,记录=(复核.画中画结果 if 画 else 旧.取结果)(d,项)
        需(s["素材"]["发布"] is False and s["剪辑"]["音乐"] is None,"授权异常")
        with 旧.只读库(d/"检查点.sqlite") as db:
            点=db.execute("SELECT checkpoint_id FROM checkpoints WHERE thread_id=? ORDER BY checkpoint_id DESC LIMIT 1",(号,)).fetchone()
            需(点,"缺少任务检查点")
        类,授权,问题=核终态(a,d,s,位,记录,点[0])
        镜,日志=核片(位,s,清)
        版本=核版本(a,d,位,清,技)
        影片码=清["剪辑"]["成片.mp4"]
        类,评=人工分类(号,a["生产版本"],影片码,类)
        q=s['质检']
        核原(a)
        return {**a,"代表":代表,"原目录":相对(d),"判定":类,"人工评价":评,"授权":授权,"原片":相对(位["剪辑"]/"成片.mp4"),"成片摘要":影片码,
         "历史日志":相对(位["质检"]/"完整解码.log"),"复盘来源":相对(位["复盘"]/"复盘.json"),"检查点":点[0],"文件数":sum(map(len,清.values())),"清单摘要":摘要(清),
         "版本追溯":版本,"帧率":24,"镜头":镜,"日志行":日志,"问题":问题,"技术项":q["检查"],
         "指标":{k:q[k] for k in ("帧数","秒数","音画差秒","包络相关","平均变化","媒体统计")}}
def 扫描():
    需(len(技能装载.加载())==9,"缺少稳定技能")
    结果=[];异常=[]
    for a in 样本:
        try:结果.append(一条(a))
        except Exception as e:异常.append({"任务":a["任务"],"说明":type(e).__name__+" "+str(e).replace(str(项目)+"/","")[:200]})
    if not 异常:
        需(sum(x["代表"] for x in 结果)==6 and len({x['成片摘要'] for x in 结果})==len(结果),"专题或原件重复")
    return 结果,异常

def 正式范围(h,p):
    需(h["模拟"] is False and h["批次"]==p.name and len(h["条目"])==6,"第四阶段批次异常")
def 交叉验收(案):
    # 只用当期核准汇总、封存及结果，不读取后续手工填写表或演练区。
    p=项目/"质量评测/正式记录/批次20261227003308e217f79c4049"
    核码(p/"汇总.json","28f703231366022c41afe3234cda0aec28e6dc64db25cb08f6c70bf7fa68b4c5")
    h=读(p/"汇总.json");核码(p/"计划.json",h["计划摘要"])
    正式范围(h,p)
    for x in 案:
        x['第四阶段']=None
        if not x['代表']:continue
        题=x['专题'];d=范围(p,题)
        t,=[z for z in h["条目"] if z["专题"]==题]
        核码(d/"封存.json",t["封存摘要"])
        f=读(d/"封存.json");核码(d/"结果.json",f["文件"]["结果.json"])
        y=读(d/"结果.json")
        需(y["模拟"] is f["模拟"] is False and y["批次"]==f["批次"]==p.name and y["评测版本"]==h["评测版本"] and
           y["专题"]==题 and y["技术通过"] is True and y["人工总分"] is None and y["成片摘要"]==t["成片摘要"]==x["成片摘要"] and
           t["结果"]==相对(d/"结果.json") and t["成片"]==x["原片"] and y["原证据"]["任务"]==x["任务"],"第四阶段与原件不符")
        x["第四阶段"]={"QA版本":h["评测版本"],"原件复测":t["结果"],"封存摘要":t["封存摘要"],"技术通过":True,"人工总分":None}
