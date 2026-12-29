"""独立重读源码行，输出静态边。没有 import 研究对象或运行源码。"""
import ast,json,sys,hashlib
from pathlib import Path
if __name__=='__main__':
    report=json.loads(Path('研究.json').read_text())
    path=Path(sys.argv[1])
    assert path.resolve()==path and path.parent.parent==Path(__file__).resolve().parents[1]/'资料'
    data=json.loads(path.read_text())
    assert report['快照摘要']==hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    print('AST  /  '+report['提交'][:12])
    for e in report['路径']:
        mod=ast.parse(data['文件'][e['文件']]['文本'])
        f,=[n for n in mod.body if getattr(n,'name',None)==e['函数'] and n.lineno==e['定义行']]
        assert any(isinstance(n,ast.Call) and ast.unparse(n.func)==e['调用'] and n.lineno==e['行'] for n in ast.walk(f))
        print(f"L{e['行']:<5} {e['函数']}  ->  {e['调用']}")
    print('modules = %d    call sites = %d'%(len(report['模块']),len(report['调用点'])))
