"""只读回放已保存的两次结果，重新计算归镜和波形。不启动模型。"""
import sys,json,html,re,math,os
from pathlib import Path
from decimal import Decimal as D
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 双片 import 本处,本区,记录,指纹,读,时间,绑定,项目,根,清码,清单,属性,需,正规,相对,摘要,E
from 比对 import 分配,检视,波形
from html import escape as h
def checkraw():
    seal=读(记录/'盲听完成.json')
    需(seal['调用次数']==2 and seal['人工总分'] is None and not seal['演练'],'批次状态')
    for k,v in seal['摘要'].items():需(指纹(记录/k)==v,k+' 记录变化')
    plan=读(记录/'计划.json')
    for k,v in plan['程序'].items():需(指纹(项目/k)==v,k+' 源码变化')
    engine=读(记录/'引擎.json')
    cfg=engine['参数']
    需(plan['收录摘要']==清码 and engine['仅音频输入'] and not engine['允许下载'] and cfg['initial_prompt'] is None and cfg['condition_on_previous_text'] is False and cfg['temperature']==0 and cfg['word_timestamps'],'盲听参数')
    需(指纹(清单.parent/'新片复审.html')=='e107d189b224620e97fe377c1d7eef1a8d00c1faaa940e00d2254f8b19cca591' and 读(清单)['人工评分'] is None,'人审快照变更')
    return plan
def proof(name,s):
    if name=='新仓':
        lines=[c['行'] for c in s['调用点'] if c['文件']=='src/humanize/time.py' and c['函数']=='naturaldelta' and c['调用']=='_ngettext']
        需(120//60==2 and len(lines)==13 and {204,257}<=set(lines),'调用处数')
        return {'复算':'120 秒 ÷ 60 秒/分钟 = 2 分钟。固定提交中 naturaldelta 的 _ngettext 静态调用点共 13 处，分钟在第 204 行，年份在第 257 行。未执行上游代码。','提交':s['提交'],'静态调用行':lines}
    v,m=[D(x)*D('365.25') for x in s['恒星公转周期儒略年']]
    c=m/v;days=m-3*v
    需([v,m]==[D(s['金星']),D(s['火星'])] and [i*v for i in range(1,4)]==list(map(D,s['三个节点'])) and int(c)==3 and round(c,2)==D('3.06') and round(days)==13 and round(v,1)==D('224.7') and round(m)==687 and round(3*v,1)==D('674.1'),'周期复算异常')
    return {'复算':f'按原资料平均恒星公转周期，金星 {v} 地球日，火星 {m} 地球日。三圈 {3*v} 天，余 {days} 天，约 13 天。比值 {c:.6f}，约 3.06 圈。共同零点之后完整跨线 3 次，已进入第四年。','节点地球日':[str(i*v) for i in range(1,4)],'节点火星进度':[str(i*v/m) for i in range(1,4)]}
def analyze(index,name,f,p,raw,meta,plan):
    keys=['delivery','qc','timeline','sub','source']
    files={k:正规(项目/f['files'][k].removeprefix('../../')) for k in keys}
    for k,v in files.items():需(指纹(v)==f['hashes'][k],'资料变化 '+k)
    a=读(files['delivery']);q=读(files['qc'])
    需(a.get('视频摘要',a.get('摘要'))==q['成片摘要']==f['sha'] and q['通过'] is True and len(q['检查'])==f['qc'] and all(t is True for t in q['检查'].values()),'技术回执不符')
    t=读(files['timeline']);subs=E.字幕表(files['sub'].read_text(encoding='utf-8-sig'))
    st=读(记录/(name+'解码.json'));rr=读(记录/(name+'原转写.json'));r=rr['原转写']
    需(st['成片摘要']==f['sha'] and rr['序号']==index+1 and rr['音频摘要']==st['音频摘要']==plan['音频摘要'][index]==meta['音频摘要'] and rr['样本数']*4==len(raw),'转写归属有误')
    axis=[];n=0
    for i,(m,z,sub) in enumerate(zip(t['镜头'],f['shots'],subs,strict=True),1):
        start=round(n*1000/24)
        需(n==z['first']==m['首帧'] and m['帧数']==z['frames'] and m['序']==i-1+index,'序号或帧数')
        n+=m['帧数'];end=round(n*1000/24)
        caption=m['字幕'] if index else m['字幕']['text']
        if not index:需((start,end)==(m['字幕']['startMs'],m['字幕']['endMs']),'内嵌边界')
        需((i,start,end,caption,m['口播'])==(z['n'],z['start'],z['end'],z['sub'],z['say']) and sub==dict(起=start,止=end,字=caption),'原稿与收录表冲突')
        axis.append(dict(镜=i,起=start,止=end,首帧=m['首帧'],帧数=m['帧数'],口播=m['口播'],设计字幕=caption,设计起=start,设计止=end))
    需(n==meta['帧数']==t['总帧'] and len(axis)==[9,19][index],'总帧或镜数')
    groups=分配(raw,r,axis)
    rows=[检视(m,b,g,raw) for m,b,g in zip(axis,subs,groups,strict=True)]
    需(''.join(x['识别'] for x in rows)==r['text'],'词拼接不等于整片原文')
    for x in rows:
        active=x['波形']
        x['跨镜词']=[w for w in x['词证据'] if w['跨镜能量']]
        x['声界留白毫秒']=[active['起']-x['起'],x['止']-active['止']] if active['有效毫秒'] else None
    return {**属性,'专题':name,'标题':f['title'],'任务':f['id'],'实测成片':相对(p),'成片摘要':f['sha'],'音频摘要':meta['音频摘要'],'原转写摘要':指纹(记录/(name+'原转写.json')),'收录证据摘要':清码,'依据':{k:[相对(v),指纹(v)] for k,v in files.items()},'原技术通过项':f['qc'],'总帧':n,'样本数':rr['样本数'],'整片推理秒':rr['推理秒'],'复听推理次数':0,'数值核查':proof(name,读(files['source'])),'镜头':rows,'镜数':len(rows),'状态':'盲听完成待本人复核'}
def compute():
    plan=checkraw()
    for i,it in enumerate(绑定()):
        yield analyze(i,*it,plan),it[3]
def sec(ms):return f'{ms/1000:.3f}'
def interval(l,r):return sec(l)+'–'+sec(r)
def enrich(f,raw):
    name=f['专题'];nums=读(本处/'重点.json')[name]
    for x in f['镜头']:
        i=x['镜'];label,why,*zone=nums[str(i)]
        x.update(重点=label,解释=why,短段=None)
        if zone:
            l,r=zone;需(x['起']<=l<r<=x['止'],'短段越界')
            w=波形(raw,l,r);需(w['有效毫秒']>=80,'无有效声')
            x['短段']={'起':l,'止':r,'波形':w,'重叠词':[v['原文'] for v in x['词证据'] if v['起']<r and v['止']>l]}
        x['判别']='待辨音' if (name,i) in [('新仓',6),('新仓',8),('公转',4),('公转',17)] else ('字形或近音差异' if x['差异'] else '规范后相符')
        x['已证实配音错误']=None
    rows=f['镜头']
    result=lambda key:[x['镜'] for x in rows if key(x)]
    f['统计']=dict(规范后差异镜=result(lambda x:x['差异']),待辨音=result(lambda x:x['判别']=='待辨音'),数字初筛=result(lambda x:'数字或单元格疑点' in x['疑点']),跨镜词=result(lambda x:x['跨镜词']),近静音镜=result(lambda x:x['波形']['有效毫秒']<80),漏读候选=result(lambda x:any('漏读' in s or '识别为空' in s for s in x['疑点'])),字幕偏移镜=result(lambda x:any(x['字幕减镜界毫秒'])),声界未覆盖=result(lambda x:min(x['声界留白毫秒'])<0),已证实配音错误=[],人工核验=False)
    return f
def detail(x):
    a=x['波形'];tm=interval(a['起'],a['止']);p=x['声界留白毫秒']
    note='、'.join(x['疑点']+x['说明']) or '无额外提示'
    diff='，'.join((z['参考'] or '∅')+' → '+(z['识别'] or '∅') for z in x['差异']) or '无'
    return [('口播稿',x['参考']),('外置字幕',x['实际字幕']['字']),('机器原文',x['识别']),('比对差异',diff),('镜内声界',f'{tm} 秒，头尾留白 {p[0]} / {p[1]} 毫秒，过阈值共 {a["有效毫秒"]} 毫秒'),('字幕减词界',str(x['字幕减词界毫秒'])+' 毫秒'),('初筛',note)]
def md(f):
    name=f['专题']
    lines=[f"# {f['标题']} · 逐镜听写",f"[回听](双片回听.html#{name}) · [原转写](听写记录/{name}原转写.json) · [完整词证据]({name}逐镜.json) · [原片](../../{f['实测成片']})",f"任务 {f['任务']}　成片 SHA-256 `{f['成片摘要']}`",f['数值核查']['复算'],'按成片起点计秒。对照仅为机器线索，个人评分未填。差异箭头从规范后的稿面指向识别结果，未改写原文。']
    for x in f['镜头']:
        lines.extend([f"## 第 {x['镜']} 镜 · {interval(x['起'],x['止'])} 秒 · {x['重点']}",f"[定位回听](双片回听.html#{name}{x['镜']})　{x['判别']}　{x['解释']}"])
        if (b:=x['短段']):lines.append(f"重点片段 {interval(b['起'],b['止'])} 秒，过阈值 {b['波形']['有效毫秒']} 毫秒。")
        lines.append('\n'.join(f'- **{k}**　{v}' for k,v in detail(x)))
    return '\n\n'.join(lines)+'\n'
def page(films):
    template=正规(根/'三片续核/程序/回听模板.html').read_text()
    template=template.replace('三片回听','双片回听').replace('21 镜','28 镜').replace('标注来自本机模型，复听仍用同一模型。这里不记录操作、不评分。','每片仅盲转写一次。声界为能量估计，识别差异待辨音。<br><b id="score">真人评分未填</b>　<a href="../../本轮人审/新片复审/统一入口.html">前往原人审入口</a>')
    template=template.replace('</style>','article h3{font-size:17px;margin:8px 0}.reveal p{margin:6px 0}.tag{display:inline-block}.detail{font-size:14px;color:#405e62}.blind .blindHide{display:none}</style>')
    # WebKit 不可见时 rAF 和定时器会节流；同时观察浏览器真实呈现帧。
    template=template.replace("function clearWatch()", """let callback=null;
function watchFrames(id){
 if(!v.requestVideoFrameCallback)return;
 if(callback!==null)v.cancelVideoFrameCallback(callback);
 const fn=()=>{
   callback=null;
   if(serial!==id||done||v.paused)return;
   stopAtEnd();
   if(!done)callback=v.requestVideoFrameCallback(fn);
 };
 callback=v.requestVideoFrameCallback(fn);
}
function clearWatch()""").replace("if(!v.paused)tick();","if(!v.paused){tick();watchFrames(id)}").replace("pause.textContent='暂停';tick()","pause.textContent='暂停';tick();watchFrames(serial)")
    nav=[];quick=[];items=[];rows=[];order=[]
    for f in films:
        name=f['专题'];file=f['实测成片'];title=f['标题']
        nav.append(f'<a href="#{name}">{name} · {f["镜数"]} 镜</a>')
        items.append(f'<section id="{name}"><h2>{h(title)} <span>{f["镜数"]} 镜</span></h2><div class="reveal"><p class="detail">{h(f["数值核查"]["复算"])}</p><p class="detail"><a href="{name}逐镜.md">逐镜说明</a>　<a href="{name}逐镜.json">词与波形</a>　<a href="听写记录/{name}原转写.json">原转写</a>　<a href="../../本轮人审/新片复审/新片复审.html#{f["任务"]}">本片人审 ↗</a></p></div>')
        for x in f['镜头']:
            i=x['镜'];tag=name+str(i);label=f'{name} · 镜 {i}'
            if x['判别']=='待辨音' or tag=='公转15':quick.append(f'<a href="#{tag}">{name} {i} · {x["重点"]}</a>')
            items.append(f'<article id="{tag}"><div class="line"><b>{label}</b><time>{interval(x["起"],x["止"])} 秒</time><span class="tag reveal">{x["判别"]}</span></div><div class="play">')
            for kind,b in [('整镜',x),('重点',x['短段'])]:
                if not b:continue
                l,r=b['起'],b['止']
                if (tag,kind) in [('新仓8','重点'),('公转15','重点'),('公转17','整镜')]:order.append(len(rows))
                rows.append(dict(file=str(项目/file),hash=f['成片摘要'],start=l,stop=r,topic=name,num=i,kind=kind))
                items.append(f'<button data-file="../../{file}" data-start="{l}" data-stop="{r}" data-label="{label} · {kind}" aria-pressed="false">▶ {kind} <time>{interval(l,r)}</time></button>')
            items.append('</div><div class="reveal"><h3>'+h(x['重点'])+'</h3><p><b>口播稿　</b>'+h(x['参考'])+'</p><p><b>盲转写　</b>'+h(x['识别'])+'</p><p class="detail">'+h(x['解释'])+'</p><details><summary>字幕、声界与差异</summary><dl>')
            for k,val in detail(x):
                if k not in ('口播稿','机器原文'):items.append(f'<dt>{k}</dt><dd>{h(val)}</dd>')
            items.append('</dl></details></div></article>')
        items.append('</section>')
    template=template.replace('<!--目录-->',''.join(nav)).replace('<!--重点-->',''.join(quick)).replace('<!--逐镜-->',''.join(items))
    return template,dict(name='双片回听',rows=rows,order=order,legacy=False,人工总分=None,评分入口=False)
def stringify(x):return x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
def main():
    films=[enrich(f,raw) for f,raw in compute()]
    outputs={}
    for f in films:
        tag=f['专题'];outputs[tag+'逐镜.json']=f;outputs[tag+'逐镜.md']=md(f)
        print(tag,f['统计'])
    html,plan=page(films)
    outputs['双片回听.html']=html;outputs['测试记录/播放计划.json']=plan
    需(len(plan['order'])==3 and len(films)==2 and sum(x['镜数'] for x in films)==28 and all(x['人工总分'] is None and x['人工评价'] is None for x in films),'范围有误')
    report={**属性,'原审片页未填':True,'原转写次数':2,'镜数':28,'定位数':len(plan['rows']),'声波重算':True,'输入与明细摘要匹配':True,'摘要':{k:摘要(stringify(x).encode()) for k,x in outputs.items()},'盲听封存':指纹(记录/'盲听完成.json'),'程序':{p.name:指纹(p) for p in [本处/'对照.py',本处/'重点.json',根/'三片续核/程序/回听模板.html']}}
    outputs['自动核对.json']=report
    for k,v in outputs.items():
        p=本区/k;data=stringify(v)
        if sys.argv[1]=='整理' and not p.exists():E.写(p,data)
        if sys.argv[1]=='整理' and k in ('双片回听.html','自动核对.json') and 正规(p).read_bytes()==(本区/'测试记录/首测留存'/k).read_bytes():
            p.write_text(data)
        需(正规(p).read_text()==data,'复算不一致 '+k)
    print('文件逐字复算一致',len(plan['rows']),'个回听位置；真实评分为空；未推理')
if __name__=='__main__':main()
