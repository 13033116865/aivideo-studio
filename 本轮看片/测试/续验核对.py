"""仅复核四片入口使用的首轮证据和续验批次。只读，不启动浏览器。"""
from 首轮核对 import 首轮核对
from 复核 import 区分增量
from 收录 import *
from datetime import datetime
def 续验():
    report=首轮核对()
    d=本页/'记录'
    first=读(d/'首轮复核.json')
    now=report['静态复核']
    added=now.pop('新增核验文件摘要')
    需(report==first,'首轮证据不再匹配')
    old=读(d/'首轮文件摘要.json')
    for n,h in old['文件'].items():
        path=本页/n if n!='测试/复核.py' else 本页/'留存/四片首轮/复核.py.txt'
        需(指纹(path)==h,'首轮文件变化 · '+n)
    data=读(d/'全程播放AdgokX/实测.json')
    需(data['页面离线'] and data['已退出'] and not data['试排'] and not data['异常'] and data['非本地请求']==0
       and data['脚本摘要']==指纹(本页/'测试/浏览器.cjs') and data['通播脚本摘要']==指纹(本页/'测试/通播.cjs')
       and data['入口摘要']==now['页面摘要'],'通播批次无效')
    for n,h in data['截图'].items(): 需(指纹(d/'全程播放AdgokX'/n)==h,'通播截图变化')
    info=读(本页/now['核验记录'])['逐项']
    receipt=读(根/'主题制作/实产核验/实片复核.json')
    r=receipt['实产回执']
    需(r['SHA256']==info['数据解析']['原件摘要']['video'] and r['帧数']==683 and r['技术通过项数']==18 and
       receipt['解码退出码']==receipt['解码错误字节']==0 and r['成片']==info['数据解析']['原件']['video'][3:],'实产复核不符')
    ops=data['操作']
    需([x['影片'] for x in ops]==[k for k,v in info.items() if v['状态']=='收录'],'片单不符')
    total=drop=points=shots=0
    results=[]
    for x in ops:
        k=x['影片']; p=info[k]; samples=x['进度样本']
        需(x['成片摘要']==p['原件摘要']['video'] and x['片尾'] and x['解码音频字节']>0 and
          x['总计帧']==p['完整解码帧数'] and 0<=x['丢帧']<x['总计帧'] and
          abs(x['末时刻']-x['总计帧']/24)<.045 and abs(x['进度条']-x['末时刻'])<.002 and
          all(b[0]>=a[0] for a,b in zip(samples,samples[1:])) and
          len(set(s[2] for s in samples))==p['字幕逐条一致'],'通播核查未通过 · '+k)
        total+=x['总计帧'];drop+=x['丢帧'];points+=len(samples);shots+=p['字幕逐条一致']
        results.append({field:x[field] for field in ('影片','末时刻','总计帧','丢帧','进度条','解码音频字节','片尾')})
    load=[float(line.split()[2]) for line in (d/'续验/通播负载.txt').read_text().splitlines() if '系统平均负载' in line]
    before={'片.mp4':['甲',1,2]}
    需(区分增量(before,before|{'主题制作/实产核验/新增.json':['乙',2,3]})=={'主题制作/实产核验/新增.json':'乙'},'增量记录异常')
    for change in ({},{'片.mp4':['乙',1,2]},{'片.mp4':['甲',1,3]},before|{'来源/未指定.mp4':['乙',2,3]}):
        try: 区分增量(before,change)
        except 拒收: continue
        raise 拒收('增量检查漏检')
    return dict(时间=datetime.now().astimezone().isoformat(),入口摘要=now['页面摘要'],首轮交付含留存一致数=len(old['文件']),
              增量复核测试='新增核验记录单列，原件缺失、摘要变更、修改时间变更及其他目录增件均拒收',
              统一入口新增核验=added,原件及留存一致数=now['原件及留存文件一致数'],复测批次='全程播放AdgokX',
              通播=results,总计帧=total,丢帧=drop,丢帧百分比=round(drop*100/total,2),进度样本=points,镜头数=shots,
              一分钟平均负载范围=[min(load),max(load)],采样次数=len(load),浏览器已退出=data['已退出'],页面非本地请求=data['非本地请求'],
              说明='静音自动通播。未作人工听审或评分，尚不能确认流畅播放。')
if __name__=='__main__':print(json.dumps(续验(),ensure_ascii=False,indent=2))
