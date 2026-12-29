"""离线回归。使用实际归档文件和明确标记的内存目录夹具。禁止请求外部页面。"""
import ast
from copy import deepcopy
import json
import sys
import urllib.parse
from unittest.mock import patch
from 公共 import 需, 读, 写, 摘要, 路径
from 入口 import 区, 根, 前证, 仓, 提交, 复算, 逐行, 研读, 指定采集
from 取证 import 载入, 采集 as 旧采集
from 候选取证 import 采集
from 目录 import 条目, 包根, 核包

实测 = 区/'记录/公开研读202612291858205b936e'
实测摘要 = '812baefb223c30e275d71d4663ad0e7fe6408e91cc5eb3ec054a3e85db8bbc39'
两库 = (
    ('python-pillow/Pillow','bdb90fd209a0e2cbbb82f55c7d2edcd22a68ccdc','pad','src/PIL',
     [('pad',442,'contain'),('contain',350,'image.resize')]),
    ('yaml/pyyaml','a93e028b5f193cbd80e188f983fa2ff8d30c02f2','safe_load','lib/yaml',
     [('safe_load',125,'load'),('load',81,'loader.get_single_data')]),
)


def 禁止(事件, 参数):
    if 事件.startswith(('subprocess.', 'socket.', 'os.exec', 'os.system', 'os.fork', 'os.spawn', 'os.posix_spawn')):
        raise RuntimeError('离线回归不允许网络和子进程')


def 项(p,t='directory'):
    return dict(path=p,contentType=t)


def 回放(cls,data,主页,树表):
    """回放采样决策，只替换网络页面获取。原读取凭证只取自既有归档。"""
    请求=[]
    class 本地(cls):
        def 页面(self,kind='',path='',sha='',plain=False):
            请求.append([kind,path])
            if not kind:
                self.sha=data['提交']
                self.meta=data['项目']
                self.events=data['访问']
                raw=主页
            elif kind=='blob':
                需(sha==data['提交'] and path in data['文件'],'未收录文件')
                return data['文件'][path]
            else:
                需(kind=='tree' and sha==data['提交'] and path in 树表,'未声明目录 '+path)
                raw=树表[path]
            if cls is 旧采集:
                return {v['path']:v['contentType'] for v in raw if 路径(v['path']) and v['path'].rpartition('/')[0]==path}
            return 条目(path,raw)
    return 本地(data['仓库'],None).抓取(data['提交']),请求


def 测试(d):
    sys.addaudithook(禁止)
    明细=[]
    def 检(类,名,ok,**kw):
        明细.append(dict(类别=类,项目=名,通过=bool(ok),**kw))
        if not ok:print('未通过',类,名)
    def 拒(类,名,fn,匹配=''):
        try:fn()
        except ValueError as e:
            检(类,名,匹配 in str(e),原因=str(e))
        else:检(类,名,False)
    需(读(实测/'状态.json')['通过'] is True,'缺少通过的真采集')
    data=读(实测/'资料.json',6000000)
    树=读(实测/'目录证据.json')
    r,证=复算(data,树)
    检('实际归档','快照及程序指纹',摘要(data)==实测摘要==(实测/'校验.txt').read_text().strip()
       and all(摘要((根/n).read_bytes())==h for n,h in 读(实测/'程序指纹.json').items()))
    检('实际归档','原研读器复算一致',r==读(实测/'研究.json') and 证==读(实测/'调用核对.json'),调用=证)
    事件=[json.loads(x) for x in (实测/'访问.jsonl').read_text().splitlines()]
    统计=读(实测/'采集统计.json')
    头='https://github.com/'+仓
    检('实际归档','访问记录、来源、次数、大小与耗时',事件==data['访问'] and len(事件)==统计['请求']==11
      and sum(x['字节'] for x in 事件)==统计['响应字节']<=40000000 and 统计['用时秒']<180
      and all(x['退出']==0 and x['状态']=='200' and 0<x['字节']<=12000000
      and (x['地址']==头 or any(x['地址'].startswith(头+'/'+k+'/'+提交+'/') for k in ('tree','blob'))) for x in 事件),统计=统计)
    源=data['文件']['src/humanize/time.py']['文本']
    i18n=data['文件']['src/humanize/i18n.py']['文本']
    导入=any(isinstance(n,ast.ImportFrom) and n.lineno==14 and n.level==1 and n.module=='i18n'
           and any(a.name=='_ngettext' and a.asname is None for a in n.names) for n in ast.parse(源).body)
    定义=any(isinstance(n,ast.FunctionDef) and n.name=='_ngettext' and n.lineno==131 for n in ast.parse(i18n).body)
    检('实际归档','直接调用与显式导入的目标行',导入 and 定义 and 证[1]['行']==257 and 证[1]['调用']=='_ngettext'
      and 证[1]['目标文件']=='src/humanize/i18n.py' and 证[1]['目标行']==131,
      导入原行=源.splitlines()[13],定义原行=i18n.splitlines()[130])
    首页=树[0]['原始条目']
    目录表={data['包目录']:树[1]['原始条目']}
    原记录=读(前证/'03-首选主页.json')
    检('目录回放','原失败时预查和本次首页均声明折叠目录',原记录['提交']==提交 and 原记录['根目录']['src/humanize']=='directory'
      and 项('src/humanize') in 首页 and 'src' not in 树[0]['保留'])
    拒('目录回放','同一批真实条目按原第57行过滤并回放原抓取',lambda:回放(旧采集,data,首页,目录表),'未发现受支持的 Python 包')
    后,序列=回放(采集,data,首页,目录表)
    检('目录回放','候选抓取及原解析器恢复一致',后==data and 研读(后,'naturaltime')==r,内存调用序列=序列)
    for repo,sha,entry,pkg,预期 in 两库:
        snap,a=载入(repo,sha)
        原报=研读(a,entry)
        定位=逐行(a,原报)
        检('两仓实证',repo+' 真实快照与调用',原报['包目录']==pkg and len(原报['模块'])==6
          and [(e['函数'],e['行'],e['调用']) for e in 定位]==预期 and 研读(a)['路径']==原报['路径'],
          快照=snap.name,快照摘要=摘要(a),许可=原报['许可'],调用=定位)
        # 目录结构夹具仅用于回放选择逻辑，不能充当 GitHub 采集凭证。
        base=pkg.partition('/')[0]
        顶=[项(p,'file') for p in a['文件'] if '/' not in p]
        子=[项(p,'file') for p in a['模块清单']]
        目录={base:[项(pkg)],pkg:子}
        if base=='src':
            目录[base].append(项('src/libImaging'))
            目录['src/libImaging']=[]
        旧,原序=回放(旧采集,a,顶+[项(base)],目录)
        新,新序=回放(采集,a,顶+[项(base)],目录)
        检('两仓目录夹具',repo+' 普通目录',原序==新序 and 旧==新==a and 研读(新,entry)==原报,模拟页面序列=新序)
        新,新序=回放(采集,a,顶+[项(pkg)],{pkg:子+[项(pkg+'/其他')]})
        检('两仓目录夹具',repo+' 折叠目录',新==a and 研读(新,entry)==原报 and [x[1] for x in 新序 if x[0]=='tree']==[pkg],模拟页面序列=新序)
        拒('两仓目录夹具',repo+' 不允许缺少包初始化文件',lambda:回放(采集,a,顶+[项(pkg)],{pkg:[v for v in 子 if not v['path'].endswith('/__init__.py')]}),'__init__')
    for p in ['src/', 'lib//包','src/../bad','lib/a/b','src/pkg.py','lib/foo-bar','src/.git','src/_private',
              'src/2pkg','src/class','lib/tests','src/tools','src/docs','lib/vendor','src/aaa?x','src/one two','lib/a\\b','src/%2F','src/'+'a'*56]:
        拒('无效目录',p,lambda:条目('',[项(p)]))
    for p in ['other/pkg','/src/name','../lib/name','src\\name','x/src/name']:
        检('无效目录','过滤 '+p,条目('',[项(p)])=={})
    for t in ['file','submodule','symlink','link']:
        拒('无效目录',t,lambda:条目('',[项('lib/pkg',t)]))
    for other in ['src','lib','src/pkg','lib/pkg','src/extra']:
        拒('无效目录','多个根项 '+other,lambda:条目('',[项('src/pkg'),项(other)]))
    for key in ('src/pkg/sub/__init__.py','src/other/__init__.py','src/pkg/../__init__.py'):
        拒('无效目录',key,lambda:核包('src/pkg',条目('src/pkg',[项(key,'file')])))
    拒('无效目录','包初始化文件是链接',lambda:核包('lib/pkg',{'lib/pkg/__init__.py':'symlink'}))
    for name,修改 in [
        ('提交不符',lambda a:a.update(提交='1'*40)),('仓库名称不符',lambda a:a.update(仓库='another/name')),
        ('身份编号不符',lambda a:a['项目'].update(编号=9)),('派生',lambda a:a['项目'].update(派生=True)),
        ('归档',lambda a:a['项目'].update(归档=True)),('无许可',lambda a:a['文件']['LICENCE'].update(文本摘要='0'*64)),
        ('修改源码',lambda a:a['文件']['src/humanize/time.py'].update(文本='fake')),
        ('修改固定页',lambda a:a['文件']['src/humanize/time.py'].update(固定页='https://example.invalid')),
        ('超过22次',lambda a:a['访问'].extend([a['访问'][0]]*12)),
        ('超过4000万字节',lambda a:a['访问'][1].update(字节=40000001)),
        ('替换模块清单',lambda a:a.update(模块清单=[])),
        ('错误目录',lambda a:a.update(包目录='src/other'))]:
        bad=deepcopy(data)
        修改(bad)
        拒('身份许可与来源',name,lambda:复算(bad,树))
    bad=deepcopy(data)
    v=bad['文件']['LICENCE']
    v['文本']+='unapproved\n'
    v['文本摘要']=摘要(v['文本'].encode())
    拒('身份许可与来源','伪许可且重算文本摘要',lambda:研读(bad,'naturaltime'),'许可正文未核准')
    for attr,val in [('n',22),('left',0),('start',0)]:
        c=指定采集(仓,d)
        setattr(c,attr,val)
        with patch('候选取证.time.monotonic',return_value=200 if attr=='start' else c.start):
            拒('采集边界',attr,lambda:c.页面(),'预算已用完')
    c=指定采集(仓,d)
    拒('采集边界','错误提交',lambda:c.页面('tree','src/humanize','0'*40),'仅核验指定')
    拒('采集边界','错误仓库',lambda:指定采集('other/name',d).页面(),'仅核验指定')
    检('采集边界','不执行模块中的顶层语句',not any(s in sys.modules for s in ('humanize','humanize.time','humanize.i18n')))
    写(d/'测试明细.json',明细)
    合计=sum(t['通过'] for t in 明细)
    行=['# 离线回归报告','',时间戳(),'','|分组|通过|总数|','|---|---:|---:|']
    for g in dict.fromkeys(t['类别'] for t in 明细):
        rows=[t for t in 明细 if t['类别']==g]
        行.append(f'|{g}|{sum(x["通过"] for x in rows)}|{len(rows)}|')
    行.extend([f'|合计|{合计}|{len(明细)}|','','[逐项观察](测试明细.json) · [程序指纹](程序指纹.json)',
      '','humanize 实际 GET 证据独立保存。本次只读现成资料，目录夹具没有联网，也没有新增仓库快照。'])
    写(d/'报告.md','\n'.join(行)+'\n')
    print('\n'.join(行))
    需(合计==len(明细),'存在未通过用例')


def 时间戳():
    from 公共 import 时间
    return 时间()
