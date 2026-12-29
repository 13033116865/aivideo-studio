from 公共 import *
from 解析 import 研读
from 分支 import 调用集,取样
from 取证 import 快照,教案,条目,核包
import copy
def 测试(log,r):
    items=[]
    def run(name,fn,fail=False):
        try:
            v=fn()
            ok=bool(v) and not fail
        except (KeyError,ValueError,SyntaxError,TypeError) as e:
            ok=fail;v='拒绝 '+str(e)
        items.append({'项目':name,'通过':ok,'记录':v})
    data=读(快照/'资料.json')
    g=取样(data,r,教案['取样'])
    run('分钟分支在源报告之外',lambda:g['选中'][0]['行']!=r['路径'][1]['行'] and g['选中'][0]['外层条件'])
    run('第二例来自原研究',lambda:g['选中'][1]['行']==r['路径'][1]['行'])
    run('拒绝未确认的同名歧义',lambda:取样(data,r,['%d days']),True)
    run('拒绝错标签',lambda:取样(data,r,['no_such_arg']),True)
    run('目录父级跳转',lambda:条目('',[{'path':'src/../x','contentType':'directory'}]),True)
    run('无包标识',lambda:核包('src/p',{}),True)
    for key in ('提交','许可','内容','身份','路径'):
        d=copy.deepcopy(data)
        if key=='提交':d['提交']='f'*40
        if key=='许可':del d['文件'][r['许可文件']]
        if key=='内容':d['文件'][r['路径'][0]['文件']]['文本']+='\n'
        if key=='身份':d['仓库']='other/other'
        if key=='路径':d['包目录']='../x'
        run('修改'+key,lambda:研读(d,教案['入口']),True)
    for snap,entry in [('快照2026122701180135665589','safe_load'),('快照2026122701184348334d37','pad')]:
        d=根.parent/'开源研读/资料'/snap
        def sample():
            a=读(d/'资料.json')
            需(摘要(a)==(d/'校验.txt').read_text().strip(),'旧仓校验失败')
            b=研读(a,entry)
            path=取样(a,b,[])
            return {'仓库':a['仓库'],'提交':a['提交'],'入口':entry,'两步调用':[e['调用'] for e in b['路径']],'二步同名数':len(path['同名调用'])}
        run('通用复查 '+entry,sample)
    def nested():
        data={'文件':{'x.py':{'文本':"raise Exception('data')\ndef foo(x):\n    if x:\n        return bar(1)\n    else:\n        return bar(2)\n"}}}
        edges=调用集(data,{'文件':'x.py','函数':'foo','定义行':2,'调用':'bar','行':4})
        return [x['外层条件'][0][2] for x in edges]==[True,False]
    run('内存样例顶层不执行及正反条件',nested)
    写(log/'测试.json',items)
    print('通过',sum(x['通过'] for x in items),'/',len(items))
    需(all(x['通过'] for x in items),'测试失败')
