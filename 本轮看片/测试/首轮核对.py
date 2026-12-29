"""在本机读取第一轮实测和原始记录。没有启动、渲染或浏览器操作。"""
from 复核 import 复核
from 生成 import *
from collections import Counter

def 首轮核对():
    check=复核()
    log=读(本页/check['核验记录'])
    fixed={k:v for k,v in log['逐项'].items() if v['状态']=='收录'}
    需(check['页面摘要']=='afbe1885319b09fdeadf62bc677084abe8989b54fef425c2ca05f42625de072a','仅复核首轮定版入口，刷新后另立批次')
    results=[]; screenshots={}
    for batch,script,field in [('浏览器实测GJuvve','交互','交互脚本摘要'),('全程播放p8NllF','通播','通播脚本摘要'),('原片对照YwmtZL','原片对照','对照脚本摘要')]:
        d=本页/'记录'/batch
        a=读(d/'实测.json')
        需(a['入口摘要']==check['页面摘要'] and not a['试排'] and a['已退出'] and
           a['页面离线'] and not a['异常'] and a['非本地请求']==0 and a['结论']!='中止','实测状态异常')
        需(指纹(本页/'留存'/batch/'浏览器.cjs.txt')==a['脚本摘要'] and
           指纹(本页/'测试'/(script+'.cjs'))==a[field],'本次运行脚本留存不符')
        for name,h in a['截图'].items():
            需(指纹(d/name)==h,'截图摘要不符')
            with Image.open(d/name) as im:
                screenshots[name]=dict(路径=str((d/name).relative_to(本页)),宽高=list(im.size),摘要=h)
                im.verify()
        results.append(a)
    ui,play,control=results
    需(len(screenshots)==12 and len(ui['关联'])==78 and len(ui['操作'])==8,'实测项数不足')
    expected={str(上轮.relative_to(根)),str((本页/check['核验记录']).relative_to(根))}
    for r in fixed.values():
        expected.update(str((本页/u).resolve().relative_to(根)) for k,u in r['原件'].items() if k not in ('sub','license','report'))
        expected.update(str((本页/u).relative_to(根)) for u in r['预览摘要'])
    summary={}
    for mode in ['桌面','窄屏']:
        links=[a for a in ui['关联'] if a['视口']==mode]
        paths={(本页/a['文件']).resolve() for a in links}
        需(len(links)==len(paths)==39 and {str(p.relative_to(根)) for p in paths}==expected,'关联文件集合不一致')
        for a in links:
            需(指纹((本页/a['文件']).resolve())==a['摘要'],'打开后文件发生变化')
        ops=[a for a in ui['操作'] if a['视口']==mode]
        需([a['影片'] for a in ops]==list(fixed),'交互片单不符')
        jumps=Counter()
        for a in ops:
            rec=fixed[a['影片']]
            需(a['进度']>a['初读'] and a['声音轨字节']>0 and a['已呈现及丢弃帧']>a['丢弃帧'] and
               (a['宽'],a['高'])==(1920,1080),'起播无效')
            spots=[(x['方式'],x['镜']) for x in a['跳播']]
            n=rec['字幕逐条一致']
            需(spots==([(kind,j) for kind in ('分镜','字幕') for j in range(1,n+1)] if mode=='桌面' else
               [('分镜',2),('分镜',n),('字幕',1),('字幕',3)]),'缺跳播位置')
            for j in a['跳播']:
                需(0<=j['暂停']-j['应起']<1.55,'跳播偏移异常')
                jumps[j['方式']]+=1
        summary[mode]=dict(起播片数=len(ops),跳播=dict(jumps),关联打开=len(links))
    detail=[]; count=dropped=samples=0
    需([x['影片'] for x in play['操作']]==list(fixed),'通播片单不符')
    for x in play['操作']:
        r=fixed[x['影片']]; pts=x['进度样本']
        需(x['成片摘要']==r['原件摘要']['video'] and x['总计帧']==r['完整解码帧数'] and
          x['解码音频字节']>0 and x['片尾'] and abs(x['末时刻']-x['总计帧']/24)<.045 and
          abs(x['进度条']-x['末时刻'])<.002 and len(set(s[2] for s in pts))==r['字幕逐条一致'] and
          all(q[0]>=p[0] for p,q in zip(pts,pts[1:])),'通播进度核对不符')
        detail.append({k:x[k] for k in ('影片','总计帧','丢帧','末时刻','进度条','末镜','解码音频字节','片尾')})
        count+=x['总计帧'];dropped+=x['丢帧'];samples+=len(pts)
    direct=control['操作'][0]
    需(direct['成片摘要']==play['操作'][0]['成片摘要'] and direct['片尾'] and direct['倍率']==1,'对照原片不符')
    return dict(静态复核=check,交互=summary,首轮高负载=dict(各片=detail,采样次数=samples,浏览器总计帧=count,
        丢帧=dropped,丢帧百分比=round(100*dropped/count,2),首片直开对照={k:direct[k] for k in ('总计帧','丢帧','末时刻')}),
        待办='等本人通知工作台定版后再补第五片并低负载复测。未验证流畅度，未人工视听或评分。',截图=screenshots)

if __name__=='__main__':print(json.dumps(首轮核对(),ensure_ascii=False,indent=2))
