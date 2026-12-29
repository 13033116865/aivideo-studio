"""独立静态检查。仅处理已定位函数的语法，不能求值或导入项目。"""
import ast, json, hashlib, sys
from pathlib import Path
def 核(ok):
    if not ok:raise ValueError('静态证据缺失或有歧义')
def 语句(data,edge):
    src=data['文件'][edge['文件']]['文本']
    mod=ast.parse(src)
    fn,=[n for n in mod.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==edge['函数'] and n.lineno==edge['定义行']]
    return fn
def 调用集(data,edge):
    fn=语句(data,edge)
    found=[]
    def scan(node,guards):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)):return
        if isinstance(node,ast.If):
            scan(node.test,guards)
            for child in node.body:scan(child,guards+[(node.lineno,ast.unparse(node.test),True)])
            for child in node.orelse:scan(child,guards+[(node.lineno,ast.unparse(node.test),False)])
            return
        if isinstance(node,ast.Call) and ast.unparse(node.func)==edge['调用']:
            found.append({'文件':edge['文件'],'函数':fn.name,'调用':edge['调用'],'行':node.lineno,
              '外层条件':[list(g) for g in guards], '字符串实参':[v.value for v in node.args if isinstance(v,ast.Constant) and type(v.value)==str],
              '位置参数':[ast.unparse(x) for x in node.args]})
        for sub in ast.iter_child_nodes(node):scan(sub,guards)
    for item in fn.body:scan(item,[])
    核(sum(v['行']==edge['行'] for v in found)==1)
    return sorted(found,key=lambda v:v['行'])
def 取样(data,r,markers):
    a,b=r['路径']
    核((a['目标文件'],a['目标'],a['目标行'])==(b['文件'],b['函数'],b['定义行']))
    first=调用集(data,a); second=调用集(data,b)
    def select(label):
        hits=[x for x in second if label in x['字符串实参']]
        if len(hits)>1:hits=[x for x in hits if x['行']==b['行']]
        核(len(hits)==1)
        return hits[0]
    selected=[select(label) for label in markers]
    核(len(set(v['行'] for v in selected))==len(markers))
    return {'入口调用':first,'同名调用':second,'选中':selected,'限制':'只列语法上的外层 if 条件，前置 return 和实际运行路径需要对照上下文。'}
def 输出(data,r,markers):
    g=取样(data,r,markers)
    a,b=r['路径']
    return [f"AST   {a['函数']} -> {a['调用']}", f"{b['函数']} -> {b['调用']}   /   {len(g['同名调用'])} sites"]+[f"L{v['行']:<4} {v['调用']}   {label!r}   {v['位置参数'][-1]}" for v,label in zip(g['选中'],markers,strict=True)]
if __name__=='__main__':
    p=Path(sys.argv[1])
    核(p.resolve()==p and p.parent.parent==Path(__file__).resolve().parents[1]/'资料')
    data=json.loads(p.read_text())
    r=json.loads(Path('研究.json').read_text())
    markers=json.loads(Path('脚本.json').read_text())['取样']
    核(r['快照摘要']==hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest())
    for line in 输出(data,r,markers):print(line)
