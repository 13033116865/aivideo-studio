"""原解析.py 的研读和报告两函数局部候选，保留原来源核验及选路。"""
import re
from 公共 import 仓名, 版本, 需, 地址, 摘要
from 解析 import 许可, 行号, 结构, 选路
from 声明 import 核查

def 研读(data,entry=None):
    repo=仓名(data['仓库']);sha=版本(data['提交'])
    需(data['项目']['归档'] is False and type(data['项目']['编号'])==int,'元数据异常')
    需(0<len(data['访问'])<=22 and sum(e['字节'] for e in data['访问'])<=40_000_000,'超出采集限额')
    需(data['访问'][0]['地址']=='https://github.com/'+repo and any(e['响应摘要']==data['项目']['主页摘要'] and e['状态']=='200' and e['地址']=='https://github.com/'+repo for e in data['访问']),'无主页凭证')
    需(1<=len(data['文件'])<=10,'文件数异常')
    files={}
    for p,v in data['文件'].items():
        url=地址(repo,sha,p)
        e=v['读取']
        需(v['原路径']==p and v['固定页']==url and e in data['访问'] and e['地址'] in (url,url+'?plain=1') and e['状态']=='200' and e['退出']==0,'资料路径、提交或来源冲突')
        t=v['文本']
        需(0<len(t.encode())<550000 and 摘要(t.encode())==v['文本摘要'],'资料内容被修改')
        files[p]=t
        if p.endswith('.py') and p!='setup.py':
            需(p in data['模块清单'] and p.rpartition('/')[0]==data['包目录'],'不属于所选包')
    许可项=[p for p in files if re.fullmatch(r'LICEN[CS]E(?:\.(?:md|txt|rst))?',p,re.I)]
    说明项=[p for p in files if re.fullmatch(r'README(?:\.(?:md|txt|rst))?',p,re.I)]
    需(len(许可项)==1 and len(说明项)==1,'缺少唯一的许可或 README 文件')
    lp,rp=许可项[0],说明项[0]
    lic=许可(files[lp])
    mp,pr,lines=核查(files,lic,lp)
    name=pr['name']
    norm=lambda s: re.sub('[-_.]+','-',s.lower())
    需(norm(name)==norm(repo.split('/')[1]),'项目名与仓库不一致，需人工审查')
    ri=行号(files[rp],r'^(?:#*\s*)?'+re.escape(name)+r'\b')
    rd=files[rp].splitlines()
    需(len(rd)>3,'README 不完整')
    mods,classes,calls,nodes=结构(files)
    path,args=选路(calls,nodes,entry,files[rp])
    def ref(p,n):return 地址(repo,sha,p)+'#L'+str(n)
    refs={'说明':ref(rp,ri),'许可':ref(lp,1),'项目元数据':ref(mp,lines['name']),'许可证声明':ref(mp,lines['license']),'Python要求':ref(mp,lines['requires-python'])}
    if pr.get('描述状态'):
        refs['动态字段声明']=ref(mp,lines['dynamic'])
    for i,x in enumerate(path,1):
        for tag,k in [('定义','定义行'),('调用','行')]:refs[f'第{i}步{tag}']=ref(x['文件'],x[k])
        if x['目标']:refs[f'第{i}步目标']=ref(x['目标文件'],x['目标行'])
    info={'仓库':repo,'提交':sha,'快照摘要':摘要(data),'项目':data['项目'],'元数据':pr,'字段行':lines,
          'README摘录':[x for x in rd[ri-1:ri+6] if x.strip() and '<' not in x and 'http' not in x][:3],'许可':lic,'许可文件':lp,
          '包目录':data['包目录'],'包内候选数':len(data['模块清单']),'模块':mods,'继承':classes,'调用点':calls,'路径':path,
          '入口参数':args,'依据':refs,'边界':'静态名称解析，仅覆盖抽样模块。分支、同名覆盖、动态分派及运行时行为需另证。'}
    return info

def 报告(r):
    pr=r['元数据']
    out=['# '+r['仓库']+' · 源码研读','',f"提交 [{r['提交']}](https://github.com/{r['仓库']}/commit/{r['提交']})　｜　公开项目编号 {r['项目']['编号']}　｜　采集 {r['项目']['时间']}",
         '',f"发行名 {pr['name']}，版本 {pr.get('version') or '未声明'}，Python {pr['requires-python']}，许可 {r['许可']}。仅限本机私用，保留许可全文。",'',
         '项目自述与 README 片段（未验证上游主张）','']
    if pr['description'] is None:
        out.extend([pr['描述状态']+'。未执行构建，未从 README 或代码推断。','', 'README 独立摘录',''])
    else:
        out.append('    '+pr['description'])
    out.extend('    '+s for s in r['README摘录'])
    out.extend(['','## 入口和调用位置','',r['边界'],''])
    for i,e in enumerate(r['路径'],1):
        msg=f"[{e['文件']} · {e['函数']} 第 {e['行']} 行]({r['依据'][f'第{i}步调用']}) → `{e['调用']}`"
        if e['目标']:msg+=f" → [{e['目标文件']} 第 {e['目标行']} 行]({r['依据'][f'第{i}步目标']})"
        out.append(f"{i}. {msg}（{e['方式']}）")
    out.extend(['','## 包结构','',f"目录 {r['包目录'] or '仓库根'} 的 {r['包内候选数']} 个候选模块中研读 {len(r['模块'])} 个。完整类、函数、导入及调用点见同目录研究.json。",''])
    for p,m in r['模块'].items():
        out.append(f"- [{p}]({地址(r['仓库'],r['提交'],p)})　{m['行数']} 行，{len(m['类'])} 个顶层类，{len(m['函数'])} 个顶层函数。包内导入 {'、'.join(m['包内导入']) or '未见显式相对导入'}")
    out.extend(['','## 固定行证据','']+[f"- [{k}]({v})" for k,v in r['依据'].items()])
    return '\n'.join(out)+'\n'
