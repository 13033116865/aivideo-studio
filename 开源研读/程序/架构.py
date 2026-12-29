"""从选定入口的参数和方法名，补查抽样包内可定位的定义及继承线索。"""
import ast,re
from 公共 import 地址,写
from 解析 import 名称,函数

def 架构(d,r,data):
    def link(p,n,k):
        return f"[{k} · {p} L{n}]({地址(r['仓库'],r['提交'],p)}#L{n})"
    trees={p:ast.parse(data['文件'][p]['文本']) for p in r['模块']}
    classes={};methods={}
    for p,t in trees.items():
        for node in t.body:
            if isinstance(node,ast.ClassDef):
                classes.setdefault(node.name,[]).append((p,node))
                for m in node.body:
                    if isinstance(m,函数):methods.setdefault(m.name,[]).append((p,node.name,m.lineno))
    out=['# 包结构与入口参数','','依据固定提交的抽样模块。调用语句、形参绑定和同名方法候选分别列出。继承图不推断实际方法分派顺序。','','## 相对导入','']
    for p,mod in r['模块'].items():
        names=mod['包内导入']
        if names:out.append(f"- {link(p,1,p.split('/')[-1])} → "+'、'.join(names))
    out.extend(['','## 调用点与实参',''])
    roots=[]
    for edge in r['路径']:
        p=edge['文件']
        found=[x for x in ast.walk(trees[p]) if isinstance(x,ast.Call) and x.lineno==edge['行'] and 名称(x.func)==edge['调用']]
        if len(found)!=1:continue
        call=found[0]
        desc=link(p,edge['行'],edge['函数']+' → '+edge['调用'])
        args=[名称(x) or '表达式' for x in call.args]
        out.append('- '+desc+'，位置参数 '+('、'.join(args) or '无'))
        if edge['目标']:
            target=trees[edge['目标文件']]
            fn=next((x for x in ast.walk(target) if isinstance(x,函数) and x.lineno==edge['目标行']),None)
            if not fn:continue
            for arg,param in zip(args,[*fn.args.posonlyargs,*fn.args.args]):
                if arg in classes:roots.append(arg)
                out.append('  - '+arg+' → 形参 '+param.arg)
            for a in ast.walk(fn):
                if isinstance(a,ast.Assign) and isinstance(a.value,ast.Call) and 名称(a.value.func) in {x.arg for x in fn.args.args} and 名称(a.targets[0]):
                    out.append('  - '+link(edge['目标文件'],a.lineno,名称(a.targets[0])+' 由 '+名称(a.value.func)+'(...) 创建'))
        elif '.' in edge['调用']:
            name=edge['调用'].split('.')[-1]
            for q,cls,n in methods.get(name,[])[:8]:
                out.append('  - 同名方法候选 '+link(q,n,cls+'.'+name))
                roots.append(cls)
    out.extend(['','## 可查的类和基类',''])
    seen=set()
    while roots and len(seen)<20:
        k=roots.pop(0)
        if k in seen or k not in classes:continue
        seen.add(k)
        for p,node in classes[k]:
            bases=[名称(x) or '动态基类' for x in node.bases]
            out.append('- '+link(p,node.lineno,k)+' → '+('、'.join(bases) or '未显式列基类'))
            roots.extend(bases)
    if not seen:out.append('本次入口未发现可继续定位的类。')
    写(d/'架构线索.md','\n'.join(out)+'\n')
