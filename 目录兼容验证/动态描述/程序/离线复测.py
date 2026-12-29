"""固定三份归档。仅在内存制作负例，不导入归档源码。"""
import ast
from copy import deepcopy
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

区=Path(__file__).resolve().parents[1]
根=区.parents[1]
原区=根/'开源研读/程序'
固定={
 'pyparsing':('快照2026122918590818814c6f','pyparsing/pyparsing',91262163,'0c614e2d8a1d0d15e7b88b577dc71d0280210b0e',
       'ebe2d95870d8f7b6d5f3faf00ee9b4b3fc6cf10deca6bdc166a0df5d3f1d51f0','make_html_tags','MIT'),
 'Pillow':('快照202612270132588046caa4','python-pillow/Pillow',5171600,'bdb90fd209a0e2cbbb82f55c7d2edcd22a68ccdc',
       '4ca9a87f86fde6d501f3b0c006080f3db3376e788f2fc1c4b3bf45dbf29fc4c4','pad','MIT-CMU'),
 'PyYAML':('快照20261227013232ba9bfb4c','yaml/pyyaml',2700147,'a93e028b5f193cbd80e188f983fa2ff8d30c02f2',
       '7429f1e7b9baf013bc771dcfa4c509517ea7e175efdfd4b2c9aae3255fa5f303','safe_load','MIT')}
原码={'公共.py':'43856fbc382893aec787d33ea556293ba63c69b3e5c9201594b077b2a118dab8',
    '解析.py':'bcfaa8c4af4243ec305b8037eed991573ea7abc31176577cedd305ce48d0f0ca'}
for n,h in 原码.items():
    p=原区/n
    if p.resolve()!=p or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
        sys.exit('原程序变化，请复核 '+n)
sys.path[:0]=[str(区/'程序'),str(原区)]
from 公共 import 摘要, 写, 读, 时间, 需, 地址
import 解析 as 原
import 候选


def 禁止(事件, 参数):
    if 事件.startswith(('subprocess.', 'os.exec', 'os.system', 'os.fork', 'os.spawn', 'os.posix_spawn', 'socket.')):
        raise RuntimeError('离线检查禁止联网和运行其他程序')


def 载入(名):
    号,仓,编号,提交,锁,入口,许可=固定[名]
    d=根/'开源研读/资料'/号
    for p in (d/'资料.json',d/'校验.txt'):
        需(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'快照文件重定向')
    data=读(d/'资料.json',6000000)
    需(摘要(data)==锁 and (d/'校验.txt').read_text()==锁+'\n','完整快照与基准不一致')
    需((data['仓库'],data['项目']['编号'],data['提交'])==(仓,编号,提交) and data['项目']['派生'] is False
      and data['项目']['归档'] is False,'项目身份不符')
    return data


def 调用(data,r):
    结果=[]
    for i,x in enumerate(r['路径'],1):
        p=x['文件']
        t=data['文件'][p]['文本']
        n,=[v for v in ast.parse(t).body if isinstance(v,ast.FunctionDef)
            and v.name==x['函数'] and v.lineno==x['定义行']]
        hit,=[v for v in ast.walk(n) if isinstance(v,ast.Call) and v.lineno==x['行'] and ast.unparse(v.func)==x['调用']]
        url=地址(data['仓库'],data['提交'],p)+'#L'+str(hit.lineno)
        需(r['依据'][f'第{i}步调用']==url,'调用来源行不符')
        结果.append({**x,'调用原行':t.splitlines()[hit.lineno-1],'表达式':ast.get_source_segment(t,hit),'定位':url})
    return 结果


def 复测(d):
    明细=[]
    def 检(组,名,ok,**细节):
        明细.append(dict(分组=组,测试=名,通过=bool(ok),**细节))
        if not ok:print('未通过',组,名,细节,flush=True)
    def 拒(组,名,fn,原因=''):
        try:fn()
        except ValueError as e:
            检(组,名,原因 in str(e),实际=str(e))
        else:检(组,名,False,实际='错误放行')
    data=载入('pyparsing')
    原文={k:v['文本'] for k,v in data['文件'].items()}
    文件名='pyproject.toml'
    原始=原文[文件名]
    入口='make_html_tags'
    原许可=原.许可(原文['LICENSE'])
    源,字段,行=原.元数据(原文)
    拒('前后对照','原程序真实拒绝',lambda:原.研读(data,入口),'元数据缺失或与许可冲突')
    检('前后对照','原许可一致，静态描述为空',原许可==字段['license']=='MIT' and 字段['description']==''
      and 字段['version']=='动态版本（未执行构建）' and 字段['name']=='pyparsing' and 字段['requires-python']=='>=3.9')
    写(d/'原失败复现.json',dict(快照=固定['pyparsing'][0],原解析器=原码['解析.py'],原元数据=字段,
           声明原行=原始.splitlines()[10],原字段行=行,许可正文识别=原许可,观察=明细[:]))
    r=候选.研读(data,入口)
    写(d/'研究.json',r)
    文=候选.报告(r)
    写(d/'研读报告.md',文)
    证=调用(data,r)
    写(d/'调用核对.json',证)
    print('原报错',明细[0].get('实际'))
    print('候选',r['元数据'],r['字段行'])
    for x in 证:print(x['文件'],x['函数'],x['定义行'],x['行'],x['表达式'])
    pr=r['元数据']
    检('前后对照','保留快照及严格许可',r['快照摘要']==摘要(data)==固定['pyparsing'][4] and r['许可']==pr['license']=='MIT')
    检('前后对照','未填入推断描述',pr['description'] is None and pr['描述状态']=='动态描述未求值'
      and pr['动态字段']==['version','description'] and pr['version']=='动态版本（未执行构建）' and '动态描述未求值' in 文)
    检('前后对照','来源行定位',r['字段行']=={'name':6,'license':9,'dynamic':11,'requires-python':12}
      and r['依据']['动态字段声明']==地址(data['仓库'],data['提交'],文件名)+'#L11')
    检('前后对照','两处调用和参数',[(x['文件'],x['函数'],x['定义行'],x['行'],x['表达式']) for x in 证]==[
      ('pyparsing/helpers.py','make_html_tags',903,931,'_makeTags(tag_str, False)'),
      ('pyparsing/helpers.py','_makeTags',844,895,'resname.replace(":", " ")')])
    检('前后对照','仅第一步声明目标',证[0]['目标行']==844 and 证[0]['目标']=='_makeTags'
      and 证[1]['目标行'] is None and 证[1]['目标'] is None and 证[1]['方式']=='调用表达式')
    for name in ('Pillow','PyYAML'):
        a=载入(name)
        e=固定[name][5]
        old=原.研读(a,e)
        new=候选.研读(a,e)
        calls=调用(a,new)
        检('两仓回归',name+' 原报告与结构完全一致',new==old and 原.报告(old)==候选.报告(new)
           and new['许可']==固定[name][6],快照=固定[name][0],元数据=new['元数据'])
        检('两仓回归',name+' 默认与指定选路及 AST',候选.研读(a)==原.研读(a) and len(calls)==2
           and new['路径']==原.研读(a)['路径'],调用=calls)
    # 仅内存中替换文本并重算该文件摘要，让拒绝测试实际抵达元数据检查。
    def 替换(t,文件=文件名):
        v=deepcopy(data)
        v['文件'][文件].update(文本=t,文本摘要=摘要(t.encode()))
        return 候选.研读(v,入口)
    dynamic='dynamic = ["version", "description"]'
    for 名,替 in [
        ('缺失描述','dynamic = ["version"]'),('缺失版本','dynamic = ["description"]'),
        ('两者均缺',''),('空清单','dynamic = []'),('字符串冒充数组','dynamic = "version,description"'),
        ('数组含非字符串','dynamic = ["version","description", 1]'),('重复描述','dynamic = ["description","description","version"]'),
        ('重复版本','dynamic = ["version","version","description"]'),('大小写错误','dynamic = ["Description","version"]'),
        ('动态许可','dynamic = ["license","version","description"]'),('动态名称','dynamic = ["name","version","description"]'),
        ('动态 Python 约束','dynamic = ["requires-python","description","version"]'),
        ('静态动态描述冲突',dynamic+'\ndescription="同一字段"'),('空静态仍冲突',dynamic+'\ndescription=""'),
        ('静态动态版本冲突',dynamic+'\nversion="2.0"'),('空静态版本冲突',dynamic+'\nversion=""'),
        ('静态描述为空白','dynamic = ["version"]\ndescription="  "'),('静态描述多行','dynamic = ["version"]\ndescription="a\\nb"'),
        ('空静态版本','dynamic = ["description"]\nversion=""'),
        ('版本来源伪装','dynamic = ["description"]\nversion="动态版本（未执行构建）"'),
        ('版本类型错','dynamic = ["description"]\nversion=12'),

        ('只有注释中的声明','# '+dynamic),('重复 dynamic 键',dynamic+'\n'+dynamic)]:
        拒('动态字段反例',名,lambda:替换(原始.replace(dynamic,替)))
    拒('动态字段反例','其他表的动态声明',lambda:替换(原始.replace(dynamic,'dynamic=["version"]')+'\n[tool.fake]\ndynamic=["description"]\n'),'缺少字段或动态声明 description')
    for 名,旧,新 in [
        ('缺名','name = "pyparsing"',''),('名称不符','name = "pyparsing"','name = "other"'),
        ('无许可声明','license = "MIT"',''),('冲突声明','license = "MIT"','license = "Apache-2.0"'),
        ('许可来源冲突','license-files = ["LICENSE"]','license-files = ["other"]'),
        ('许可表矛盾','license = "MIT"','license = {text="MIT", file="else"}'),
        ('Python 约束缺失','requires-python = ">=3.9"',''),('Python 约束无效','requires-python = ">=3.9"','requires-python = "bad"')]:
        拒('其他元数据反例',名,lambda:替换(原始.replace(旧,新)))
    拒('许可与来源','改许可并重算文本摘要',lambda:替换(原文['LICENSE']+'Additional clause\n','LICENSE'),'许可正文未核准')
    for 名,改 in [
        ('移除许可证',lambda x:x['文件'].pop('LICENSE')),
        ('提交变化',lambda x:x.update(提交='0'*40)),
        ('地址变化',lambda x:x['文件'][文件名].update(固定页='https://example.invalid')),
        ('缺主页凭证',lambda x:x['项目'].update(主页摘要='0'*64)),
        ('超限',lambda x:x['访问'].extend([x['访问'][0]]*15)),
        ('源文件变化',lambda x:x['文件']['pyparsing/helpers.py'].update(文本='changed'))]:
        v=deepcopy(data)
        改(v)
        拒('许可与来源',名,lambda:候选.研读(v,入口))
    for 名,新,动态,版本 in [
        ('仅动态描述','version="1.2"\ndynamic=["description"]',True,'1.2'),
        ('仅动态版本','description="explicit"\ndynamic=["version"]',False,'动态版本（未执行构建）'),
        ('全静态','description="explicit"\nversion="1.2"',False,'1.2'),
        ('动态数组换行','dynamic=[\n"description",\n"version",\n]',True,'动态版本（未执行构建）')]:
        x=替换(原始.replace(dynamic,新))
        检('声明正例',名,x['元数据']['description']==(None if 动态 else 'explicit') and x['元数据']['version']==版本 and x['路径']==r['路径'])
    检('声明正例','其他表的同名键不误定位',替换('[tool.fake]\nname="fake"\ndynamic=["other"]\n'+原始)['字段行']['dynamic']==14)
    检('原件保护','原件再次载入不变',data==载入('pyparsing') and not any(x in sys.modules for x in ['pyparsing','pyparsing.helpers','yaml','PIL']))
    写(d/'测试明细.json',明细)
    总数=len(明细)
    通过=sum(x['通过'] for x in 明细)
    rows=['# 动态描述离线复测','',时间(),'','|分类|通过|总数|','|---|---:|---:|']
    for g in dict.fromkeys(x['分组'] for x in 明细):
        q=[x for x in 明细 if x['分组']==g]
        rows.append(f'|{g}|{sum(x["通过"] for x in q)}|{len(q)}|')
    rows.extend([f'|合计|{通过}|{总数}|','','[原失败复现](原失败复现.json) · [候选报告](研读报告.md) · [调用核对](调用核对.json) · [实测明细](测试明细.json)',
                 '','真实归档只读。合成正反例仅在内存修改副本。无联网、构建、目标包导入或渲染。'])
    写(d/'测试报告.md','\n'.join(rows)+'\n')
    print('\n'.join(rows))
    需(通过==总数,'有未通过项')


def 主():
    需(Path.cwd()==区 and os.environ.get('HOME')==str(区/'暂存') and sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv)==1,'请用离线运行入口')
    sys.addaudithook(禁止)
    fd=os.open(区/'记录',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        d=区/'记录'/('复测'+datetime.now().strftime('%Y%m%d%H%M%S')+uuid.uuid4().hex[:6])
        d.mkdir()
        print('记录',d.relative_to(根),flush=True)
        files=[区/'运行.command',*sorted((区/'程序').glob('*.py')),*(原区/n for n in 原码),区.parent/'交付指纹.sha256']
        写(d/'核验依据.json',dict(文件指纹={str(p.relative_to(根)):摘要(p.read_bytes()) for p in files},固定快照=固定))
        try:复测(d)
        except Exception as e:
            写(d/'状态.json',dict(通过=False,异常=type(e).__name__,原因=str(e)[:250],时间=时间()))
            raise
        写(d/'状态.json',dict(通过=True,时间=时间()))
    finally:os.close(fd)


if __name__=='__main__':
    主()
