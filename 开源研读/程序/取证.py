"""仅提取公开源码页的结构字段。绝不渲染响应、解包、下载二进制或根据文档追链接。"""
from 公共 import *
import subprocess,time

class 采集:
    def __init__(self,repo,log):
        self.repo=仓名(repo)
        self.log=log
        self.left=40_000_000
        self.start=time.monotonic()
        self.n=0
        self.identity=None
        self.events=[]
    def 页面(self,kind='',path='',sha='',plain=False):
        需((not kind and not path and not sha) or (kind in ('tree','blob') and 路径(path) and 版本(sha)),'非指定对象')
        url='https://github.com/'+self.repo+(f'/{kind}/{sha}/{path}' if kind else '')+('?plain=1' if plain else '')
        for i in range(2):
            需(self.n<22 and self.left>0 and time.monotonic()-self.start<180,'公开读取预算已用完')
            self.n+=1
            print('公开只读',self.n,kind,path or self.repo,flush=True)
            # -q 禁用用户配置，无认证、重定向、Cookie、来源标头或请求体。
            q=subprocess.run(['/usr/bin/curl','-q','--proxy','http://127.0.0.1:7897','--proto','=https','--max-time','18',
                 '--connect-timeout','7','--max-filesize',str(min(self.left,12_000_000)),'-sS','-w','%{http_code}',url],
                 stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=22)
            b=q.stdout[:-3];status=q.stdout[-3:].decode('ascii','ignore')
            self.left-=len(b)
            ev={'地址':url,'时间':时间(),'状态':status,'退出':q.returncode,'字节':len(b),'响应摘要':摘要(b)}
            self.events.append(ev)
            with (self.log/'访问.jsonl').open('a') as f:f.write(json.dumps(ev,ensure_ascii=False)+'\n')
            if q.returncode==0 and status=='200':break
            if i or status not in ('000','502','503','504'):raise ValueError(f'GitHub 读取失败 {status} / curl {q.returncode}')
            time.sleep(1)
        需(self.left>=0,'资料过大')
        j=re.findall(rb'<script[^>]+data-target="react-app.embeddedData"[^>]*>(.*?)</script>',b,re.S)
        需(len(j)==1,'无法识别公开源码页')
        data=json.loads(j[0])['payload']
        layout=data['codeViewLayoutRoute']
        repo=layout['repo']
        ident=(repo['ownerLogin']+'/'+repo['name'],repo['id'])
        需(repo['public'] is True and repo['private'] is False and ident[0]==self.repo and (not self.identity or self.identity==ident),'非公开或仓库身份变化')
        self.identity=ident
        if not kind:
            route=data['codeViewRepoRoute']
            self.sha=版本(route['refInfo']['currentOid'])
            self.meta={'编号':repo['id'],'默认分支':repo['defaultBranch'],'归档':repo['isArchived'],'派生':repo['isFork'],'时间':ev['时间'],'主页摘要':ev['响应摘要']}
        else:
            需(layout['path']==path and layout['refInfo']['currentOid']==sha and layout['refInfo']['name']==sha,'提交或路径不一致')
            route=data['codeViewTreeRoute'] if kind=='tree' else data['codeViewBlobLayoutRoute']
        if kind=='blob':
            lines=data.get('codeViewBlobLayoutRoute.StyledBlob',{}).get('rawLines')
            if lines is None:lines=route.get('blob',{}).get('rawLines')
            if lines is None and not plain:return self.页面(kind,path,sha,True)
            需(type(lines)==list and 0<len(lines)<=12000 and all(type(x)==str and '\n' not in x and '\0' not in x for x in lines),'源码行缺失或超限')
            text='\n'.join(lines)+'\n'
            需(len(text.encode())<550000,'单文件超限')
            return {'原路径':path,'固定页':地址(self.repo,sha,path),'读取':ev,'文本摘要':摘要(text.encode()),'文本':text}
        return {v['path']:v['contentType'] for v in route['tree']['items'] if 路径(v['path']) and v['path'].rpartition('/')[0]==path}
    def 抓取(self,指定=None):
        top=self.页面()
        sha=self.sha
        需(not 指定 or 版本(指定)==sha,'在线只采当前默认分支，可传提交号拒绝漂移。历史提交用本机快照')
        需(self.meta['归档'] is False,'归档工程仅供人工查阅')
        files={}
        def get(p):
            files[p]=self.页面('blob',p,sha)
        def one(pat,required=True):
            hit=[p for p,t in top.items() if t=='file' and re.fullmatch(pat,p,re.I)]
            需(len(hit)==1 if required else len(hit)<=1,'顶层文件缺失或有歧义 '+pat)
            if hit:get(hit[0])
        one(r'LICEN[CS]E(?:\.(?:md|txt|rst))?')
        from 解析 import 许可
        许可(next(iter(files.values()))['文本'])
        one(r'README(?:\.(?:md|txt|rst))?')
        one(r'pyproject\.toml',False)
        if 'pyproject.toml' not in files or not re.search(r'(?m)^\[project\]',files['pyproject.toml']['文本']):
            one(r'setup\.py')
        skip={'test','tests','docs','tools','examples','scripts','benchmarks','build','dist','ci','checks','demo','examples','packaging','vendor','wheels'}
        roots=[p for p in ('src','lib') if top.get(p)=='directory']
        base=roots[0] if roots else ''
        items=self.页面('tree',base,sha) if base else top
        name=self.repo.split('/')[1].lower().replace('-','_')
        dirs=[p for p,t in items.items() if t=='directory' and p.split('/')[-1].lower() not in skip and not p.split('/')[-1].startswith('_')]
        def priority(p):
            s=p.split('/')[-1].lower()
            return (s!=name,not name.endswith(s),s)
        names=sorted(dirs,key=priority)
        package=''
        for package in names[:3]:
            mod=self.页面('tree',package,sha)
            if mod.get(package+'/__init__.py')=='file':break
        else:
            mod=items;package=base
        py=[p for p,t in mod.items() if t=='file' and p.endswith('.py') and p.split('/')[-1] not in ('setup.py','conftest.py','selftest.py') and not p.split('/')[-1].startswith('test_')]
        pref=['__init__',name,'core','api','main','image','imageops','loader','constructor','resolver','composer','parser','utils']
        def rank(p):
            k=Path(p).stem.lower()
            return pref.index(k) if k in pref else (100 if k.startswith('_') or k.endswith('plugin') else 50),k
        需(py,'未发现受支持的 Python 包')
        for p in sorted(py,key=rank)[:6]:get(p)
        return {'仓库':self.repo,'提交':sha,'项目':self.meta,'包目录':package,'模块清单':sorted(py),'文件':files,'访问':self.events}

def 保存(data):
    d=新建('资料','快照')
    写(d/'资料.json',data)
    h=摘要(data)
    写(d/'校验.txt',h+'\n')
    print('提交',data['提交'],'资料摘要',h)
    return d

def 载入(repo,sha=None,标识=None):
    仓名(repo)
    if sha:版本(sha)
    found={}
    for d in sorted((根/'资料').glob('快照*')):
        需(d.resolve()==d and d.is_dir(),'资料目录异常')
        if 标识 and d.name!=标识:continue
        if not (d/'校验.txt').is_file():continue
        data=读(d/'资料.json',6_000_000)
        if data.get('仓库')!=repo or (sha and data.get('提交')!=sha):continue
        p=d/'校验.txt'
        需(p.resolve()==p and p.stat().st_size==65 and p.read_text()==摘要(data)+'\n','离线快照摘要不符')
        found[data['提交']]=(d,data)
    需(len(found)==1,'没有可用快照或存在多个版本，请先联网研读或指定完整提交')
    return next(iter(found.values()))
