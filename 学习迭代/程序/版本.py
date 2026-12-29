"""从上游任务本身的版本定义重算。历史版缺失的模块不推定为现版。"""
from 公用 import *
from importlib.metadata import version

def 源表(p):
    return {str(f.relative_to(p)):指纹(f) for f in sorted(p.rglob('*')) if f.is_file() and "__pycache__" not in f.parts}
def 稳定():
    p=项目/"代码库"
    fs=[*p.glob('*.py'),*p.glob('*.json'),*p.glob('*.txt'),*p.glob('*.command'),*p.glob('技能库/*/SKILL.md')]
    fs+=[f for f in (p/'制作引擎').iterdir() if f.suffix in ('.json','.jsx','.cjs')]
    return {str(f.relative_to(p)):指纹(f) for f in sorted(fs)}
def 核版本(a,d,位,清,技):
    题=a["专题"];版=a["生产版本"];号=d.name
    稳=稳定()
    需(摘要(稳)==next(t for t in 样本 if t["任务"].startswith("任务989dc4a"))["生产版本"],"稳定引擎变化")
    说明="源码清单复算"; 源={};文件版=None
    if 题=="月球":
        if 号.startswith('任务235'):
            说明="仅有原任务生产摘要、交接协议与产物，首轮独立源码未找到"
        elif 号.startswith('任务649'):
            中=读(本区/'资料/月球中版源码摘要.json')
            源=中['文件'];需(摘要(源)==版,"中版源码摘要不符");说明="来自本机 Git 对象 "+中["提交"]
        else:源=稳;说明="稳定版 4bb1abc 已复算"
    elif 题 in ('开源解说','四季'):
        根=项目/'跨主题验证';p=根 if a['终件']=='交付.json' else 根/'研究记录/首轮候选'
        源={'候选程序/'+k:v for k,v in 源表(p/'候选程序').items()}
        源['运行.command']=指纹(p/'运行.command')
        for k in ['验收资料/开源项目.json','验收资料/四季科普.json','验收资料/核验依据/来源摘录.json']:
            源[k]=指纹(根/k)
        需(摘要([摘要(稳),源,version('requests'),version('langgraph')])==版,"跨主题版本漂移")
        说明=相对(p)+"，按基线及依赖重算"
    else:
        p=d.parents[1]
        if 题=='画中画':
            路=d/'版本.json';文件版=读(路);源=文件版
            for n,h in 源.items():核码(范围(项目,n),h)
        else:
            路=位["选题"]/("版本依据.json" if 题=="教育" else "版本.json")
            文件版=读(路)
            表=文件版.get("环境",文件版)
            需(表.get('基线版本',表.get('稳定库摘要'))==摘要(稳),"稳定库版本不符")
            源=表.get('程序',表.get('源文件'))
            for n,h in 源.items():
                f=范围(p,n)
                if 号.startswith("任务c6bd") and n in ("程序/基础.py","程序/画面/小测.jsx"):
                    f=范围(p/'调研记录/首版留存',Path(n).name)
                核码(f,h)
        需(摘要(文件版)==版,"原件内的版本摘要不符")
        说明=相对(路)+" 对应源码已核实"
    约={}
    for 键,p in 位.items():
        x=读(p/'交接.json')
        if "技能" in x:
            y=x["技能"];约[键]={n:y[n] for n in ("name","version","revision","role") if n in y}|{"协议摘要":摘要(y)}
        else:约[键]={"角色":x["角色"],"协议":"画中画独立交接，未逐项声明技能版本","交接摘要":清[键]["交接.json"]}
    模板={k:h for k,h in 源.items() if k.endswith((".jsx",".cjs"))}
    技能={k:h for k,h in 源.items() if k.endswith('/SKILL.md')}
    if 题 in ("教育","企业"):技能={k:h for k,h in 稳.items() if k.endswith('/SKILL.md')}
    质={k:h for k,h in 源.items() if k.endswith(('成片检查.py','验片.py','教学.py','制作.py','流程.py','检验.py'))}
    if 题!='月球':质['代码库/成片检查.py']=稳['成片检查.py']
    return {"生产摘要":版,"来源":说明,"源码清单":源,"模板及组件源码":模板,"技能来源指纹":技能,"实际交接":约,
        "质检源码":质,"质检交接":约["质检"],"成片模板实例":清["剪辑"]["时间轴.json"],
        "动画组件实例":清["动画"]["动画.json"],"分镜实例":清["分镜"]["分镜.json"],"质检结果实例":清["质检"]["质检.json"]}
