from 公共 import *
from 取证 import 教案,载入,快照
from 分支 import 取样
def 方案(r):
    c=教案
    _,data=载入(r['仓库'],r['提交'],快照.name)
    refs=r['依据'].copy()
    a,b=r['路径']
    g=取样(data,r,c['取样'])
    需(len(g['同名调用'])==c['同名数量'],'口播引用数量与实际不符')
    for k,(p,m,n,token) in c['定位'].items():
        lines=data['文件'][p]['文本'].splitlines()
        需(1<=m<=n<=len(lines) and any(token in s for s in lines[m-1:n]),'教案与原文不符 '+k)
        refs[k]=地址(r['仓库'],r['提交'],p)+f'#L{m}-L{n}'
    scenes=[]
    for kind,title,say,keys,words in c['场景']:
        需(len(say)<=30 and all(k in refs for k in keys) and not re.search(r'[A-Za-z0-9]|第.+行',say),'旁白须直接讲含义')
        scenes.append({'构图':kind,'标题':title,'口播':say,'字幕':say,'出处':[refs[k] for k in keys],'图注':words})
    return {'类型':'分支讲解','标题':c['标题'],'镜头':scenes,'引用':refs,'取样':c['取样'],'源行':[x['行'] for x in g['选中']]}
