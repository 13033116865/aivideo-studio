"""只允许本机已复核的四季十镜候选。固定命令、任务号、回执、草稿和原任务互相对照。"""
import io
from PIL import Image
import subprocess,threading,json,os,signal,re,time,contextlib
from 证据 import ROOT,HOME,need,require,regular,read_bytes,sha,now,Blocked,SEASON
from 草稿 import exact,lines,Conflict,record
ENTRY='改稿试制/运行.command'

def encode(data):
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def job_id(data):
    return '任务'+sha(encode([data['id'],data['binding'],data['version']]))[:32]

def validate(p,f):
    require(p['film'])
    need(p['film']==SEASON and f['topic']=='为什么会有四季','仅四季支持出样')
    need(len(p['versions'])>0 and p['approved']>=3,'请先另存脚本并通过研究、脚本、分镜复核')
    need(p['binding']==[f['task'],f['version'],f['hash'],f['batch']],'草稿原片绑定变化')
    pairs=lines(p,f)
    need(len(pairs)==10,'须保留十组口播和字幕')
    old=[[s['line'],s['caption']] for s in f['shots']]
    clean=lambda v:re.sub('[^一-鿿0-9]','',v)
    need(any(list(map(clean,x))!=list(map(clean,y)) for x,y in zip(pairs,old)),'与原片没有实质改动，请另存改稿')
    for i,(a,b) in enumerate(pairs,1):
        need(len(a)<=40 and len(b)<=30,f'第{i}镜过长，口播上限 40 字，字幕上限 30 字')
    need(sum(len(a) for a,_ in pairs)<=260,'全稿口播超过 260 字')
    data={k:p[k] for k in ('id','film','rev','binding','approved')}
    data.update(version=len(p['versions']),lines=pairs)
    return data

def unique(pairs):
    need(len(pairs)==len(dict(pairs)),'回执含重复字段')
    return dict(pairs)

def read_receipt(raw,data):
    need(len(raw)<=2048 and len(raw.splitlines())==1,'回执格式不符')
    receipt=json.loads(raw,object_pairs_hook=unique)
    exact(receipt,'任务','成片','摘要')
    task=receipt['任务']
    need(task==job_id(data) and re.fullmatch(r'任务[0-9a-f]{32}',task) and
         receipt['成片']==f'改稿试制/试制任务/{task}/成片.mp4' and
         re.fullmatch('[0-9a-f]{64}',receipt['摘要']),'回执路径或任务绑定异常')
    return receipt

def timecode(ms):
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def inspect(receipt,data,lock=None):
    r=read_receipt(encode(receipt),data)
    d=(ROOT/r['成片']).parent
    raw=read_bytes(d/'交付.json',2**20)
    if lock:need(lock==sha(raw),'交付已变化，停止播放')
    a=json.loads(raw,object_pairs_hook=unique)
    first=a['草稿']
    exact(first,'id','film','rev','approved','binding','version','lines')
    need(encode(first)==encode(data) and first['approved'] in (3,4),'交付版本不符，请核对首次提交的修订号')
    need(all(a[k]==v for k,v in r.items()) and a['原任务']==data['binding'][0] and
         a['人工总分'] is a['人工评价'] is None and
         a['发布'] is a['自动发布'] is a['外发'] is a['事实已核实'] is False and a['费用元']==0,'交付与当前稿不匹配')
    def read(name):
        b=read_bytes(d/name,48*1024**2)
        need(sha(b)==a['文件'][name],name+' 摘要不符')
        return b
    b=read('成片.mp4')
    need(sha(b)==r['摘要'] and r['摘要']!=data['binding'][2],'返回媒体摘要异常')
    need(json.loads(read('草稿.json'))==first,'导出稿与成片稿不符')
    q=json.loads(read('质检.json'))
    need(a['质检']==q and q['通过'] is True and all(x is True for x in q['检查'].values()) and
         {'动态画面','冻结','完整解码计数','字幕为当前稿','逐帧时间戳','旁白对齐','十镜语音与排镜'}<=set(q['检查'])
         and q['人工总分'] is None and q['发布'] is q['事实已核实'] is False,'新片质检未通过')
    t=json.loads(read('时间轴.json'))
    srt=read('字幕.srt').decode()
    need(t['帧率']==24 and len(t['镜头'])==10 and t['总帧']==a['帧数']==q['帧数'],'帧数不匹配')
    frames=[];total=0;subs=[]
    for m,pair in zip(t['镜头'],data['lines'],strict=True):
        sub=m['字幕']
        need(m['首帧']==total and type(m['帧数']) is int and 24<=m['帧数']<=288 and
             [m['口播'],sub['text']]==pair and sub['startMs']==round(total*1000/24) and
             sub['endMs']==round((total+m['帧数'])*1000/24),'字幕或声音脚本不一致')
        subs.append(f"{len(frames)+1}\n{timecode(sub['startMs'])} --> {timecode(sub['endMs'])}\n{pair[1]}")
        frames.append([total,m['帧数']])
        total+=m['帧数']
    need(total==t['总帧']<=1440 and srt=='\n\n'.join(subs)+'\n','字幕时码与当前稿不符')
    return b,dict(receipt=r,lock=sha(raw),timeline=frames,frames=total,checks=q['检查'],created=a['时间'])

class Engine:
    def __init__(self,store):
        self.store=store
        self.thread=None
        self.started=None
        self.calls=0
    def submit(self,body):
        exact(body,'id','rev','version')
        with self.store.mutex:
            items=self.store.get()
            i=body['id']
            if type(i) is not str or i not in items:raise Blocked()
            p=items[i]
            need(self.store.active is None,'本机正在试制，请等待当前任务完成')
            if type(body['rev'])!=int or type(body['version'])!=int or body['rev']!=p['rev'] or body['version']!=len(p['versions']):
                raise Conflict()
            data=validate(p,self.store.films[p['film']])
            prev=p.get('trial',{})
            if prev.get('version')==data['version'] and prev.get('state')=='ready':
                raise ValueError('此版本已出样，可直接查看')
            need(p['rev']<797,'项目记录已满')
            self.verify_backend()
            packet=encode(data)
            need(len(packet)<=16384)
            name='导出稿'+sha(packet)[:24]+'.json'
            self.export(name,packet)
            p['trial']=dict(state='busy',version=data['version'],start=now(),request=data,export=name)
            self.store.put(items,SEASON)
            self.store.active=i
            self.started=time.monotonic()
            self.thread=threading.Thread(target=self.run,args=(data,packet),daemon=False)
            self.thread.start()
            return p
    def export(self,name,packet):
        try:
            fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=self.store.fd)
        except FileExistsError:
            need(read_bytes(self.store.base/name,16384)==packet,'已有导出文件异常')
            return
        with os.fdopen(fd,'wb') as fp:
            fp.write(packet);fp.flush();os.fsync(fp.fileno())
    def verify_backend(self):
        try:
            names=json.loads(read_bytes(HOME/'程序/后端指纹.json'))
            need(ENTRY in names and '改稿试制/程序/入口.py' in names)
            for f,h in names.items():
                need(f.startswith('改稿试制/') and sha(read_bytes(ROOT/f))==h)
        except Exception:raise ValueError('试制入口缺失或版本变更，请先核实后端')
    def run(self,data,packet):
        result=None;reason='出样未完成，请检查后台记录'
        try:
            require(SEASON)
            self.calls+=1
            print(now(),'单路出样',job_id(data),'版本',data['version'],'修订',data['rev'],'调用次数',self.calls,flush=True)
            env={'LANG':'zh_CN.UTF-8','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','PYTHONDONTWRITEBYTECODE':'1'}
            with subprocess.Popen(['/bin/zsh','-f',ENTRY],cwd=ROOT,env=env,start_new_session=True,
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as cmd:
                try:out,err=cmd.communicate(packet,timeout=895)
                except subprocess.TimeoutExpired:
                    with contextlib.suppress(ProcessLookupError):os.killpg(cmd.pid,signal.SIGKILL)
                    cmd.communicate(timeout=3)
                    raise ValueError('试制等待超时，未接收成片')
                print(now(),'后端退出码',cmd.returncode,'任务',job_id(data),flush=True)
                if cmd.returncode:
                    line=err.decode(errors='replace').strip().splitlines()[-1] if err.strip() else ''
                    if re.fullmatch(r'[一-鿿0-9 ，。；、：！？“”《》（）]{1,120}',line):reason=line
                    raise ValueError(reason)
            self.verify_backend()
            receipt=read_receipt(out,data)
            _,result=inspect(receipt,data)
        except ValueError as ex:
            if type(ex)==ValueError:reason=str(ex)[:120]
        except Exception as ex:
            print(now(),'拒收',type(ex).__name__,flush=True)
        with self.store.mutex:
            try:
                ps=self.store.get()
                p=ps[data['id']]
                require(SEASON)
                need(data==validate(p,self.store.films[SEASON]) and p['trial']['request']==data,'修订已变化')
                job=p['trial']
                job.update(end=now(),seconds=round(time.monotonic()-self.started,2))
                if result:
                    job.update(state='ready',**result)
                    record(p,'新审片版待核',result['receipt']['任务']+' · 不继承成片审批',3)
                    p['notes'][3]=''
                else:
                    job.update(state='failed',message=reason)
                self.store.put(ps,SEASON)
                print(now(),job['state'],job_id(data),job['seconds'],'秒',reason if not result else result['receipt']['摘要'],flush=True)
            except Exception as ex:
                print(now(),'未接收试制结果',type(ex).__name__,flush=True)
            finally:
                self.store.active=None
    def media(self,i,key,thumb=None):
        with self.store.mutex:
            require(SEASON)
            p=self.store.get().get(i)
            if not p or p['film']!=SEASON:raise Blocked()
            j=p.get('trial',{})
            if j.get('state')!='ready' or j['version']!=len(p['versions']) or p['approved']<3:raise Blocked()
            if j['receipt']['任务']!='任务'+key:raise Blocked()
            data=j['request']
            need(data['id']==p['id'] and data['binding']==p['binding'] and data['lines']==lines(p,None))
            if thumb is not None:
                r=read_receipt(encode(j['receipt']),data)
                d=(ROOT/r['成片']).parent
                info=read_bytes(d/'交付.json')
                need(sha(info)==j['lock'] and re.fullmatch('[0-9]',thumb))
                f='抽帧'+str(int(thumb)+1)+'.png'
                raw=read_bytes(d/f)
                need(sha(raw)==json.loads(info)['文件'][f])
                with Image.open(io.BytesIO(raw)) as im:
                    im.thumbnail((480,270));out=io.BytesIO();im.convert('RGB').save(out,'JPEG',quality=90)
                    return out.getvalue()
            b,_=inspect(j['receipt'],data,j['lock'])
            require(SEASON)
            return b
    def wait(self):
        if self.thread:self.thread.join()
