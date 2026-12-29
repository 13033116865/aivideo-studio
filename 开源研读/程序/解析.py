"""仅解析文本。AST 只认有定义可定位的调用，无法证明的动态分派另列。"""
from 公共 import *
import ast,tomllib

def 行号(t,pat):
    for i,line in enumerate(t.splitlines(),1):
        if re.search(pat,line,re.I):return i
    raise ValueError('缺少定位依据 '+pat)
def 名称(n):
    if isinstance(n,ast.Name):return n.id
    if isinstance(n,ast.Attribute):
        a=名称(n.value)
        return a+'.'+n.attr if a else ''
    return ''
def 元数据(files):
    if 'pyproject.toml' in files:
        t=files['pyproject.toml']
        pr=tomllib.loads(t).get('project')
        if pr:
            vals={k:pr.get(k,'') for k in ['name','description','license','version','requires-python']}
            if isinstance(vals['license'],dict):vals['license']=vals['license'].get('text')
            if not vals['version'] and 'version' in pr.get('dynamic',[]):vals['version']='动态版本（未执行构建）'
            return 'pyproject.toml',vals,{k:行号(t,r'^\s*'+k+r'\s*=') for k in vals if k in pr}
    t=files['setup.py']
    mod=ast.parse(t)
    defs={n.targets[0].id:n.value for n in mod.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant)}
    calls=[n for n in ast.walk(mod) if isinstance(n,ast.Call) and 名称(n.func) in ('setup','setuptools.setup')]
    需(len(calls)==1,'无法静态确认 setup 元数据')
    vals={};lines={}
    for kw in calls[0].keywords:
        if kw.arg in ('name','version','description','license','python_requires'):
            k=kw.arg.replace('python_requires','requires-python')
            v=defs.get(名称(kw.value),kw.value)
            需(isinstance(v,ast.Constant) and isinstance(v.value,str),'动态元数据不执行')
            vals[k]=v.value;lines[k]=v.lineno
    return 'setup.py',vals,lines

def 许可(t):
    # 合并空白后严格比对 MIT 全文，允许不同版权行。MIT-CMU 仅接受读过的整份文本。
    if 摘要(t.encode())=='15181e7363dca9aed78b79bebebc7fde7f1814b8bd311ea3b87ae8ccadfc185b':return 'MIT-CMU'
    a,b,c=t.partition('Permission is hereby granted')
    需(b and re.fullmatch(r'(?i)(?:(?:the )?mit license\s+)?(?:copyright [^\n]{1,200}\s+)+',a.strip()+'\n'),'未知或缺失许可')
    需(摘要(' '.join((b+c).split()).encode())=='fe2a9817987f862eaced948f0468c7f51d2fedfc48c5c505b246a49a3870e9a5','许可正文未核准')
    return 'MIT'

函数=(ast.FunctionDef,ast.AsyncFunctionDef)
def 结构(files):
    mods={};nodes={};calls=[];classes=[];imports=[]
    for p,t in files.items():
        if not p.endswith('.py') or p=='setup.py':continue
        tree=ast.parse(t)
        mods[p]={'行数':len(t.splitlines()),'类':[],'函数':[],'包内导入':[]}
        for n in tree.body:
            if isinstance(n,ast.ImportFrom) and n.level==1:
                for a in n.names:
                    target=n.module or a.name
                    if target and target not in mods[p]['包内导入']:mods[p]['包内导入'].append(target)
                    if a.name!='*':imports.append((p,a.asname or a.name,target,a.name,n.lineno))
            if isinstance(n,ast.ClassDef):
                mods[p]['类'].append(n.name)
                classes.append({'文件':p,'行':n.lineno,'类':n.name,'基类':list(filter(None,map(名称,n.bases)))})
                for m in n.body:
                    if isinstance(m,函数):nodes[p,n.name+'.'+m.name]=m
            if isinstance(n,函数):
                mods[p]['函数'].append(n.name);nodes[p,n.name]=n
    for (p,name),n in nodes.items():
        local={a.arg for a in [*n.args.posonlyargs,*n.args.args,*n.args.kwonlyargs]}
        local.update(k.id for k in ast.walk(n) if isinstance(k,ast.Name) and isinstance(k.ctx,ast.Store))
        def walk(node,returned=False):
            if isinstance(node,(*函数,ast.Lambda,ast.ClassDef)):return
            if isinstance(node,ast.Call):
                target=名称(node.func)
                if target and re.fullmatch(r'[a-zA-Z_]\w*(?:\.\w+){0,3}',target,re.ASCII):
                    key=None;how='调用表达式'
                    if (p,target) in nodes and '.' not in target and target not in local:
                        key=(p,target);how='同模块名称'
                    elif target.startswith('self.') and '.' in name and (p,name.split('.')[0]+target[4:]) in nodes:
                        key=(p,name.split('.')[0]+target[4:]);how='类内候选'
                    elif target.split('.')[0] not in local:
                        for at,alias,module,symbol,_ in imports:
                            if at!=p:continue
                            q=str(Path(p).with_name(module+'.py'))
                            candidate=symbol if target==alias else target[len(alias)+1:] if target.startswith(alias+'.') else ''
                            if (q,candidate) in nodes:key=(q,candidate);how='显式导入候选'
                    calls.append({'文件':p,'函数':name,'定义行':n.lineno,'调用':target,'行':node.lineno,'方式':how,'返回表达式':returned,
                        '目标文件':key[0] if key else None,'目标行':nodes[key].lineno if key else None,'目标':key[1] if key else None})
            for child in ast.iter_child_nodes(node):walk(child,returned or isinstance(node,ast.Return))
        for stmt in n.body:walk(stmt)
    return mods,classes,sorted(calls,key=lambda r:(r['文件'],r['行'])),nodes

def 选路(calls,nodes,entry,readme):
    edges=[x for x in calls if x['目标'] and '.' not in x['函数'] and not x['函数'].startswith('_')]
    if entry:
        edges=[x for x in edges if x['函数']==entry]
        需(len({x['文件'] for x in edges})==1,'指定的公开入口缺失、重名或无可定位的调用')
    需(edges,'当前样本没有可核验的公开入口到函数定义的静态边')
    def 子项(c):
        return [a for a in calls if a['文件']==c['目标文件'] and a['函数']==c['目标'] and a['调用']!=c['函数']]
    def score(c):
        key=c['函数']
        return (bool(re.search(r'\b'+re.escape(key)+r'\s*\(',readme)),key.startswith('safe_'),not c['目标'].startswith('_'),bool(子项(c)),c['方式']=='同模块名称',-len(key),-c['行'])
    a=max(edges,key=score)
    rest=子项(a)
    path=[a]
    if rest:path.append(max(rest,key=lambda r:(r['返回表达式'],r['目标'] is not None,'.' in r['调用'],r['行'])))
    f=nodes[a['文件'],a['函数']]
    args=[arg.arg for arg in (*f.args.posonlyargs,*f.args.args,*f.args.kwonlyargs)]
    return path,args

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
    lp,=[p for p in files if re.fullmatch(r'LICEN[CS]E(?:\.(?:md|txt|rst))?',p,re.I)]
    rp,=[p for p in files if re.fullmatch(r'README(?:\.(?:md|txt|rst))?',p,re.I)]
    lic=许可(files[lp])
    mp,pr,lines=元数据(files)
    需(pr['license']==lic and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,48}',pr['name']) and pr.get('description') and pr.get('requires-python'),'元数据缺失或与许可冲突')
    name=pr['name']
    需(re.fullmatch(r'[0-9.<>!=~,* +\-]{1,60}',pr['requires-python']) and (pr.get('version')=='动态版本（未执行构建）' or re.fullmatch(r'[0-9A-Za-z_.!+\-]{1,45}',pr.get('version',''))),'不支持的版本声明')
    需(isinstance(pr['description'],str) and 0<len(pr['description'])<=500 and len(pr['description'].splitlines())==1,'不支持的项目描述')
    norm=lambda s: re.sub('[-_.]+','-',s.lower())
    需(norm(name)==norm(repo.split('/')[1]),'项目名与仓库不一致，需人工审查')
    ri=行号(files[rp],r'^(?:#*\s*)?'+re.escape(name)+r'\b')
    rd=files[rp].splitlines()
    需(len(rd)>3,'README 不完整')
    mods,classes,calls,nodes=结构(files)
    path,args=选路(calls,nodes,entry,files[rp])
    def ref(p,n):return 地址(repo,sha,p)+'#L'+str(n)
    refs={'说明':ref(rp,ri),'许可':ref(lp,1),'项目元数据':ref(mp,lines['name']),'许可证声明':ref(mp,lines['license']),'Python要求':ref(mp,lines['requires-python'])}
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
    out.extend('    '+s for s in [pr['description'],*r['README摘录']])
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
