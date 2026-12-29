from 公用 import *
def 旧实测():
    档=项目/'知识库/历史版本/版本20261226日232341时2c557df4f12c'
    需({p.name for p in (项目/'产出视频').iterdir() if 旧.任务式.fullmatch(p.name)}=={a['任务'] for a in 样本 if a['专题']=='月球'},"旧库原生样本范围变化，停止扩读")
    原=旧库.扫描(项目/'产出视频',项目/'知识库')
    v=旧库.核验快照(档,原)
    逐条=[];分组={k:[] for k in 旧库.分组}
    for a in 样本:
        d=核原(a);号=d.name
        质=读(next(d.glob('*号质量评估师*/质检.json')))
        复=读(next(d.glob('*号复盘*/复盘.json')))
        问题=[k for k,v0 in 质['检查'].items() if v0 is False]
        try:
            x=人工评价.归类(旧.证据(d))
            分组[x["分类"]].append(x)
            状态=x["分类"]
        except (ValueError,KeyError,OSError,旧.sqlite3.Error) as e:
            状态="未适配 "+type(e).__name__+" "+str(e).replace(str(项目)+"/","")[:90]
        逐条.append({"任务":号,"专题":a["专题"],"旧库证据函数":状态,"原QA失败项":问题,"原QA冻结数":质["媒体统计"]["冻结次数"],
                   "原复盘字段":sorted(复),"原复盘建议":复.get("候选",复.get("候选经验",[])),"原复盘结构化定位":复.get("镜头定位",[])})
    文件,统计=旧库.生成文件(分组)
    原建议=json.loads(文件['候选经验.json'])
    for 行 in 逐条:
        行['旧索引结构化定位']=[m for x in 原建议 if x["任务"]==行["任务"] for m in x.get("镜头定位",[])]
    return {"核准":批准摘要(),"原生扫描":v["统计"],"旧快照":v["内容摘要"],"原程序":旧库.运行版本(),
            "扩展送检":统计,"原QA冻结数":sum(z["原QA冻结数"] for z in 逐条),
            "带镜号帧区间":sum(len(z['原复盘结构化定位'])+len(z['旧索引结构化定位']) for z in 逐条),
            "旧版输出字段":sorted(set().union(*(x.keys() for x in 原建议))),"逐项":逐条}
def 基线():
    d=新建('基线')
    r=旧实测()
    写(d/'旧版实测.json',r)
    写(d/'测量程序.json',{p.name:指纹(p) for p in [本区/'程序/公用.py',本区/'程序/旧版.py']})
    print(r['原生扫描'],r['扩展送检'],r['原QA冻结数'],r['带镜号帧区间'])
    封存(d)
