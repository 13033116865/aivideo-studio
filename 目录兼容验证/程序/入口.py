"""只对已锁定的公共仓库执行一次采集。其余程序只读本地归档。"""
import ast
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid
import hashlib
from datetime import datetime

区 = Path(__file__).resolve().parents[1]
根 = 区.parent
原程序 = 根 / '开源研读/程序'
前证 = 根 / '陌生仓库验证'
仓 = 'python-humanize/humanize'
提交 = '5455ef847853c62582bcb03092e85b042ab45ad8'
入口名 = 'naturaltime'
基线 = {'取证.py':'d24706fccd4551f466a72f58ed36753e1987322b60169b5990600ce90e327afa',
        '公共.py':'43856fbc382893aec787d33ea556293ba63c69b3e5c9201594b077b2a118dab8',
        '解析.py':'bcfaa8c4af4243ec305b8037eed991573ea7abc31176577cedd305ce48d0f0ca'}
for n, h in 基线.items():
    p = 原程序 / n
    if p.resolve() != p or hashlib.sha256(p.read_bytes()).hexdigest() != h:
        sys.exit('原程序发生变化，停止，请复核 '+n)
sys.path[:0] = [str(区/'程序'), str(原程序)]
from 公共 import 需, 摘要, 写, 读, 时间, 地址
from 解析 import 研读, 报告
from 候选取证 import 采集


class 指定采集(采集):
    def 页面(self, kind='', path='', sha='', plain=False):
        需(self.repo == 仓 and (not kind or sha == 提交), '仅核验指定仓库和提交')
        item = super().页面(kind, path, sha, plain)
        需(self.identity == (仓,466683324) and self.sha == 提交 and self.meta['默认分支']=='main'
          and self.meta['派生'] is False and self.meta['归档'] is False, '仓库身份或提交变化')
        return item


def 复算(data, 树):
    需(data['仓库']==仓 and data['提交']==提交 and data['项目']['编号']==466683324, '固定身份不符')
    需(data['项目']['默认分支']=='main' and data['项目']['派生'] is False and data['项目']['归档'] is False, '项目属性异常')
    需(data['包目录']=='src/humanize' and len(树)==2 and [x['路径'] for x in 树]==['',data['包目录']], '目录层级不符')
    from 目录 import 条目, 核包
    for x in 树:
        地址值='https://github.com/'+仓+('/tree/'+提交+'/'+x['路径'] if x['路径'] else '')
        e=x['读取']
        需(x['提交']==提交 and e in data['访问'] and e['地址']==地址值 and e['状态']=='200'
          and e['退出']==0 and 条目(x['路径'],x['原始条目'])==x['保留'],'目录与访问记录不符')
    需(树[0]['保留'].get(data['包目录'])=='directory','根层无折叠目录')
    核包(data['包目录'],树[1]['保留'])
    for p in data['文件']:
        需(树[int('/' in p)]['保留'].get(p)=='file','文件未在固定树出现')
    for 名 in ['04-首选许可','05-首选项目声明','06-首选说明','07-首选函数']:
        v=读(前证/(名+'.json'))
        需(v['提交']==提交 and v['项目']['id']==466683324 and v['文本摘要']==data['文件'][v['路径']]['文本摘要'], '既有预查不符 '+名)
    r=研读(data,入口名)
    需(r['许可']=='MIT' and len(r['模块'])<=6 and len(r['路径'])==2, '许可或两步调用不符')
    a,b=r['路径']
    需((a['文件'],a['函数'],a['定义行'],a['行'],a['调用'],a['目标行'])==
      ('src/humanize/time.py',入口名,260,303,'naturaldelta',94), '首步与预查不符')
    需((a['目标文件'],a['目标'],a['目标行'])==(b['文件'],b['函数'],b['定义行']), '第二步不在被调函数内')
    return r, 逐行(data,r)


def 逐行(data,r):
    结果=[]
    for i,x in enumerate(r['路径'],1):
        p=x['文件']
        t=data['文件'][p]['文本']
        n,=[v for v in ast.parse(t).body if isinstance(v,(ast.FunctionDef,ast.AsyncFunctionDef))
            and v.name==x['函数'] and v.lineno==x['定义行']]
        hits=[v for v in ast.walk(n) if isinstance(v,ast.Call) and v.lineno==x['行'] and ast.unparse(v.func)==x['调用']]
        需(len(hits)==1 and r['依据'][f'第{i}步调用']==地址(data['仓库'],data['提交'],p)+'#L'+str(x['行']), '静态调用不唯一或来源行不符')
        结果.append({**x,'定义原行':t.splitlines()[n.lineno-1],'调用原行':t.splitlines()[x['行']-1],
                  '定位':r['依据'][f'第{i}步调用']})
    return 结果


def 公开(d):
    c=指定采集(仓,d)
    try:
        data=c.抓取(提交)
        写(d/'资料.json',data)
        写(d/'校验.txt',摘要(data)+'\n')
        r,证=复算(data,c.trees)
        写(d/'研究.json',r)
        写(d/'研读报告.md',报告(r))
        写(d/'调用核对.json',证)
        写(d/'许可全文.txt',data['文件'][r['许可文件']]['文本'])
        print(json.dumps(证,ensure_ascii=False),flush=True)
    finally:
        写(d/'目录证据.json',c.trees)
        写(d/'采集统计.json',dict(请求=c.n,响应字节=40000000-c.left,用时秒=round(time.monotonic()-c.start,3),
          代理='http://127.0.0.1:7897',操作='公开 GitHub GET',仓库=仓,提交=提交,公开身份=c.identity))


def 主():
    需(Path.cwd()==区 and os.environ.get("HOME")==str(区/"暂存") and sys.flags.isolated and sys.dont_write_bytecode,'请通过运行.command 调用')
    需(sys.argv[1:] in (['公开研读'],['离线复测']),'未知操作')
    动作=sys.argv[1]
    fd=os.open(区/'记录',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        d=区/'记录'/(动作+datetime.now().strftime('%Y%m%d%H%M%S')+uuid.uuid4().hex[:6])
        d.mkdir()
        print('记录',d.relative_to(根),flush=True)
        文件=[*(原程序/n for n in 基线),*sorted((区/'程序').glob('*.py')),区/'运行.command']
        写(d/'程序指纹.json',{str(p.relative_to(根)):摘要(p.read_bytes()) for p in 文件})
        try:
            if 动作=='公开研读':
                公开(d)
            else:
                from 回归 import 测试
                测试(d)
        except Exception as e:
            写(d/'状态.json',dict(通过=False,时间=时间(),异常=type(e).__name__,原因=str(e)[:300]))
            raise
        写(d/'状态.json',dict(通过=True,时间=时间(),动作=动作))
        print('完成',动作,时间())
    finally:
        os.close(fd)


if __name__=='__main__':
    try:
        主()
    except Exception as e:
        print('停止',type(e).__name__,e,file=sys.stderr)
        sys.exit(2)
