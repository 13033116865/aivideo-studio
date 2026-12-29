"""只写个人草稿或测试沙盒的按专题分开的状态文件。项目名、片名、用户输入都不用作路径。"""
import re, os, secrets, stat, fcntl, threading, json, contextlib, unicodedata
from 证据 import HOME, need, now, available, require, isolate, Blocked, SEASON, IDS

STEPS=['研究','脚本','分镜','成片对照']
STATE={i:k+'草稿.json' for k,i in IDS.items()}
STATE[SEASON]='项目状态.json'
LIMIT=8*1024*1024

def exact(o,*keys):
    need(type(o) is dict and set(o)==set(keys),'输入字段不符')

def text(x,n):
    need(type(x) is str and 0<len(x)<=n and x.strip() and
         all(unicodedata.category(c) not in ('Cc','Cs','Cf') or c=='\n' for c in x),'内容为空、过长或含非法字符')
    return x.strip()

def make(f,i,name):
    return dict(id=i,film=f['id'],name=name,rev=0,binding=[f['task'],f['version'],f['hash'],f['batch']],
                versions=[],notes=['']*4,approved=0,events=[],pinned=False)

def lines(p,f):
    return p['versions'][-1]['lines'] if p['versions'] else [[s['line'],s['caption']] for s in f['shots']]

def record(p,action,detail,after=None):
    old=p['approved']
    if after is not None:p['approved']=min(after,old)
    need(len(p['events'])<800,'本项目记录已满，请另建方案')
    p['events'].append(dict(at=now(),action=action,detail=detail,invalid=STEPS[p['approved']:old],version=len(p['versions'])))
    p['rev']+=1

class Conflict(Exception):pass

class Store:
    def __init__(self,films,test):
        self.films=films
        self.mutex=threading.RLock()
        self.active=None
        self.base=HOME/('隔离测试/候选草稿' if test else '个人草稿')
        if test:
            key=os.getenv('候选验证编号','')
            need(re.fullmatch(r'(试排|浏览器实测)[A-Za-z0-9_-]{6}',key))
            self.base=self.base/key
        need(self.base.resolve(strict=True)==self.base and self.base.is_dir())
        self.fd=os.open(self.base,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        self.seal=os.fstat(self.fd)
        fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.get()
    def get(self):
        data={}
        for i,f in self.films.items():
            if not available(f):continue
            try:
                items=self.read_group(i)
                need(not data.keys() & items.keys())
                data.update(items)
            except Exception:isolate(i,'本机项目状态损坏')
        return data
    def confirm(self,group):
        """已打开的旧链接也必须检查最新草稿区，不等待页面下次心跳。"""
        with self.mutex:
            require(group)
            try:self.read_group(group)
            except Blocked:raise
            except Exception:
                isolate(group,'本机项目状态损坏')
                raise Blocked()
    def read_group(self,group):
        require(group)
        need(os.path.samestat(self.seal,self.base.stat()) and self.base.resolve()==self.base)
        try:fd=os.open(STATE[group],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=self.fd)
        except FileNotFoundError:return {group:make(self.films[group],group,self.films[group]['name'])}
        with os.fdopen(fd,'rb') as file:
            st=os.fstat(fd)
            need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=LIMIT,'草稿文件异常，停止写入')
            data=json.loads(file.read(LIMIT+1))
        need(data['format']==1 and type(data['items']) is dict and group in data['items'])
        for i,p in data['items'].items():
            need(p['film']==group)
            f=self.films[p['film']]
            need(type(i) is str and (i==p['film'] or re.fullmatch(r'd[0-9a-f]{16}',i)) and
                 i==p['id'] and p['binding']==make(f,i,'')['binding'] and 0<=p['approved']<=4
                 and len(p['notes'])==4 and p['rev']==len(p['events']),'原片版本或本机状态不匹配，停止写入')
            need(type(p['name']) is str and type(p['approved']) is int and
                 0<=len(p['versions'])<=100 and all(type(n) is str for n in p['notes']))
            need(type(p['notes']) is list and type(p['pinned']) is bool and type(p['events']) is list)
            need(all(type(a) is dict and type(a.get('invalid')) is list and
                     type(a.get('at')) is str and type(a.get('detail')) is str for a in p['events']))
            if 'trial' in p:
                j=p['trial']
                need(group==SEASON and j['state'] in ('busy','failed','ready')
                     and j['request']['id']==i and j['request']['binding']==p['binding']
                     and j['request']['version']==j['version']==len(p['versions'])
                     and j['request']['lines']==p['versions'][-1]['lines'])
                if j['state']=='ready':
                    need(type(j['frames']) is int and type(j['timeline']) is list and len(j['timeline'])==10
                         and re.fullmatch('任务[0-9a-f]{32}',j['receipt']['任务'])
                         and type(j['checks']) is dict and all(v is True for v in j['checks'].values()))
            for v in p['versions']:
                need(type(v['at']) is str and len(v['lines'])==len(f['shots']) and all(type(pair) is list and len(pair)==2 and
                     all(type(line) is str for line in pair) for pair in v['lines']))
        return data['items']
    def put(self,items,group):
        require(group)
        items={i:p for i,p in items.items() if p['film']==group}
        need(group in items)
        raw=json.dumps(dict(format=1,items=items),ensure_ascii=False,allow_nan=False,indent=1).encode()
        need(len(raw)<LIMIT,'草稿空间不足，旧状态完整保留')
        tmp='待存'+secrets.token_hex(10)
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=self.fd)
        try:
            with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            require(group)
            os.replace(tmp,STATE[group],src_dir_fd=self.fd,dst_dir_fd=self.fd)
        finally:
            with contextlib.suppress(FileNotFoundError):os.unlink(tmp,dir_fd=self.fd)
    def apply(self,a):
        with self.mutex:
            ps=self.get()
            need(type(a) is dict)
            op=a.get('op')
            if op=='new':
                exact(a,'op','film','name')
                need(len(ps)<60 and a['film'] in self.films,'项目数量已满或专题不存在')
                require(a['film'])
                f=self.films[a['film']]
                need(available(f),'原授权不在有效期')
                i='d'+secrets.token_hex(8)
                p=make(f,i,text(a['name'],36))
                need(all(t['name']!=p['name'] for t in ps.values()),'项目名已存在')
                ps[i]=p
                record(p,'新建方案','基于原片 '+f['name'])
            else:
                exact(a,'op','id','rev','value')
                if type(a['id']) is not str or a['id'] not in ps:raise Blocked()
                need(self.active!=a['id'],'正在制作审片版，已锁定本次改稿')
                p=ps[a['id']]
                f=self.films[p['film']]
                need(available(f),'原授权不在有效期')
                if type(a['rev']) is not int or a['rev']!=p['rev']:raise Conflict()
                v=a['value']
                if op=='rename':
                    v=text(v,36)
                    need(all(t['name']!=v for t in ps.values()),'名称未改变或已存在')
                    p['name']=v
                    record(p,'修改项目名',v)
                elif op=='pin':
                    need(type(v) is bool and p['pinned']!=v)
                    p['pinned']=v
                    record(p,'置顶' if v else '取消置顶','项目列表')
                elif op=='save':
                    need(type(v) is list and len(v)==len(f['shots']) and len(p['versions'])<100,'镜数不对或版本已满')
                    need(all(type(pair) is list and len(pair)==2 for pair in v))
                    edits=[[text(line,450),text(sub,450)] for line,sub in v]
                    changes=[str(i+1) for i,(u,w) in enumerate(zip(edits,lines(p,f))) if u!=w]
                    need(changes,'脚本没有改动')
                    p['versions'].append(dict(at=now(),lines=edits))
                    p.pop('trial',None)
                    record(p,'另存脚本','修改镜头 '+ '、'.join(changes),1)
                elif op in ('note','accept'):
                    job=p.get('trial',{})
                    need(type(v) is dict)
                    sample=op=='accept' and v.get('step')==3 and job.get('state')=='ready'
                    exact(v,'step','note',*(['task'] if sample else []))
                    n=v['step']
                    need(type(n) is int and 0<=n<4,'无效步骤')
                    comment=text(v['note'],800)
                    if op=='accept':
                        need(n==p['approved'],'须按研究、脚本、分镜、成片对照顺序复核')
                        if sample:
                            need(v['task']==job['receipt']['任务'],'请切换到本次审片版后再确认')
                            from 出样 import inspect
                            _,checked=inspect(job['receipt'],job['request'],job['lock'])
                            need(all(job[k]==v for k,v in checked.items()),'审片记录与交付不符')
                        p['approved']+=1
                        record(p,'本机通过 · '+STEPS[n],comment+(' · '+v['task'] if sample else ''))
                    else:
                        need(comment!=p['notes'][n],'意见没有改动')
                        record(p,'修改意见 · '+STEPS[n],comment,n)
                    p['notes'][n]=comment
                else:raise ValueError('不支持此操作')
            self.put(ps,p['film'])
            return p
