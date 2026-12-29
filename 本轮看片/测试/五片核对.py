"""核对本批入口、存档、实际点击、资料与通播。刷新产生新入口后应另立验收批次。"""
from 复核 import 复核
from 收录 import *
from collections import Counter
def 核对():
    static=复核()
    log=本页/'记录'; d=log/'五片验收'
    需(static==读(d/'静态复核.json'),'五片验收批次不匹配')
    saved=读(本页/'留存/四片定版/留存摘要.json')
    for n,h in saved.items(): 需(指纹(本页/n)==h,'留存版文件变化')
    sets=[]
    for batch,boot,script in [('浏览器实测HnGoEx',d/'交互启动脚本.cjs.txt','交互'),('四季通播biMVLA',本页/'测试/浏览器.cjs','通播')]:
        base=log/batch; a=读(base/'实测.json')
        需(a['入口摘要']==static['页面摘要'] and a['脚本摘要']==指纹(boot) and a[script+'脚本摘要']==指纹(本页/'测试'/(script+'.cjs'))
            and a['页面离线'] and a['已退出'] and not a['异常'] and not a['非本地请求'] and a['结论']!='中止','浏览器记录不符')
        for n,h in a['截图'].items():
            需(指纹(base/n)==h,'截图摘要不符')
            with Image.open(base/n) as im: im.verify()
        sets.append(a)
    ui,full=sets
    record=读(本页/static['核验记录'])['逐项']['四季改稿']
    expected={v for key,v in record['原件'].items() if key!='sub'}|set(record['预览摘要'])|{static['核验记录']}
    summary={}
    for mode in ['桌面','窄屏']:
        op,=[x for x in ui['操作'] if x['视口']==mode]
        需(op['影片']=='四季改稿' and op['时长']==44.25 and op['进度']>op['初读'] and op['声音轨字节']>0 and op['已呈现及丢弃帧']>op['丢弃帧'],'起播异常')
        links=[x for x in ui['关联'] if x['视口']==mode]
        需({x['文件'] for x in links}==expected and all(指纹((本页/x['文件']).resolve())==x['摘要'] for x in links),'关联文件不符')
        jumps=[(x['方式'],x['镜']) for x in op['跳播']]
        需(jumps==([(s,n) for s in ('分镜','字幕') for n in range(1,11)] if mode=='桌面' else
            [('分镜',2),('分镜',5),('分镜',10),('字幕',1),('字幕',3),('字幕',9)]) and
            all(0<=x['暂停']-x['应起']<1.55 for x in op['跳播']),'跳镜记录不符')
        summary[mode]=dict(跳播=dict(Counter(s for s,n in jumps)),打开资料=len(links),播放进度秒=op['进度'])
    x,=full['操作']
    需(x['片尾'] and x['成片摘要']==record['原件摘要']['video'] and x['总计帧']==1062 and x['末时刻']==44.25 and
        x['解码音频字节']>0 and len({y[2] for y in x['进度样本']})==10,'通播未完成')
    return dict(静态=static,存档一致文件数=len(saved),工作台绑定=record['工作台绑定'],交互=summary,浏览器均退出=True,
        非本地请求=0,通播进度样本=len(x['进度样本']),通播丢帧=x['丢帧'],丢帧百分比=round(100*x['丢帧']/x['总计帧'],2),
        末时刻=x['末时刻'],音频解码字节=x['解码音频字节'],人工视听='未审，未评分，改稿事实待核')
if __name__=='__main__': print(json.dumps(核对(),ensure_ascii=False,indent=2))
