from 公共 import *
from 解析 import 研读,报告
from 目录 import 条目,核包
from 分支 import 取样
教案=读(根/'教案/相对时间.json')
快照=根/'资料/固定提交'
原始=根.parent/'目录兼容验证/记录'/教案['记录']
def 文件指纹(p):
    需(p.resolve()==p and p.is_file() and p.stat().st_size<5_000_000,'资料路径、大小不合规')
    return 摘要(p.read_bytes())
def 载入(repo,sha,标识):
    需((repo,sha,标识)==(教案['仓库'],教案['提交'],快照.name),'非指定提交')
    data=读(快照/'资料.json')
    需(摘要(data)==教案['快照摘要'] and (快照/'校验.txt').read_text()==摘要(data)+'\n' and data['仓库']==repo and data['提交']==sha,'资料摘要或提交冲突')
    return 快照,data
def 核验():
    c=教案
    需(re.fullmatch('公开研读[0-9a-f]+',c['记录']),'记录编号异常')
    files={p.name:文件指纹(p) for p in 快照.iterdir()}
    需(files['研究.json']==c['研究摘要'] and all(文件指纹(原始/name)==h for name,h in files.items()),'原资料与副本不符')
    _,data=载入(c['仓库'],c['提交'],快照.name)
    需(读(快照/'状态.json')['通过'] is True,'原记录未通过')
    h=读(快照/'程序指纹.json')
    for k,v in h.items():
        p=根.parent/k
        需(p.resolve().is_relative_to(根.parent) and 文件指纹(p)==v,'取证源程序版本变化')
    访问=[json.loads(x) for x in (快照/'访问.jsonl').read_text().splitlines()]
    stat=读(快照/'采集统计.json')
    需(stat['提交']==data['提交'] and stat['公开身份']==[data['仓库'],c['编号']] and stat['请求']==len(访问) and 访问==data['访问'] and stat['响应字节']==sum(x['字节'] for x in 访问),'请求与采集统计不一致')
    需(data['项目']['编号']==c['编号'] and not data['项目']['派生'] and not data['项目']['归档'],'项目身份不符')
    tree=读(快照/'目录证据.json')
    需([x['路径'] for x in tree]==['',data['包目录']],'目录不匹配')
    for t in tree:
        e=t['读取']
        url='https://github.com/'+data['仓库']+('/tree/'+data['提交']+'/'+t['路径'] if t['路径'] else '')
        需(e in 访问 and e['状态']=='200' and e['退出']==0 and t['提交']==data['提交'] and e['地址']==url and 条目(t['路径'],t['原始条目'])==t['保留'],'目录复核失败')
    需(tree[0]['保留'][data['包目录']]=='directory','根目录证据缺失')
    核包(data['包目录'],tree[1]['保留'])
    需(all(tree[int('/' in f)]['保留'].get(f)=='file' for f in data['文件']),'目录与采集文件不符')
    for k in ['04-首选许可','05-首选项目声明','06-首选说明','07-首选函数']:
        v=读(根.parent/'陌生仓库验证'/(k+'.json'))
        需(v['提交']==data['提交'] and v['项目']['id']==c['编号'] and v['文本摘要']==data['文件'][v['路径']]['文本摘要'],'既有预查不符')
    r=研读(data,c['入口'])
    需(r==读(快照/'研究.json') and 报告(r)==(快照/'研读报告.md').read_text(),'报告与离线解析不符')
    需(data['文件'][r['许可文件']]['文本']==(快照/'许可全文.txt').read_text() and r['许可']=='MIT','许可异常')
    for i,(edge,v) in enumerate(zip(r['路径'],读(快照/'调用核对.json'),strict=True),1):
        lines=data['文件'][edge['文件']]['文本'].splitlines()
        需(v=={**edge,'定义原行':lines[edge['定义行']-1],'调用原行':lines[edge['行']-1],'定位':r['依据'][f'第{i}步调用']},'原调用核对不符')
    detail=取样(data,r,c['取样'])
    return r,{'快照':摘要(data),'文件指纹':files,'程序指纹':h,'项目编号':c['编号'],'提交':c['提交'],'许可':r['许可'],'目录':data['包目录'],'本次联网':False,'分支':detail}
