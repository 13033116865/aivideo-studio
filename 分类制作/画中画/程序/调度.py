import fcntl,sqlite3,threading,signal
from contextlib import closing
from langgraph.checkpoint.sqlite import SqliteSaver
from 基础 import *
from 核权 import 核验,非空
from 演练 import 准备
import 制作
限额={'累计节点秒':800,'执行次数':18,'每节点重试':2,'任务字节':720000000,'保留空间':2*1024**3,'帧数':上限,'付费元':0}
def 目录检查(d):
    for p in d.rglob('*'):规(p,d)
def 容量(d):
    需(shutil.disk_usage(d).free>限额['保留空间'],'磁盘不足')
    需(sum(p.stat().st_size for p in d.rglob('*') if p.is_file())<限额['任务字节'],'任务容量超限')
def 预备(a):
    if a.恢复:
        需(not (a.主题 or a.清单 or a.演练 or a.原背景 or a.演练中断),'恢复只收原任务编号')
        需(re.fullmatch(r'任务[0-9a-f]{32}',a.恢复),'编号错误')
        return 规(任务区/a.恢复,任务区),None
    需(非空(a.主题,24),'需提供 --主题，不超过24字')
    if a.演练:
        需(not a.清单,'演练不能混入外部清单')
        print('显式内部演练，仅制作固定光影实验《'+示例题+'》，使用原创图形，非真人。',flush=True)
    else:
        需(not (a.原背景 or a.演练中断),'测试选项只限显式 --演练')
        需(a.清单,'缺料。请提供本人授权讲解视频、主画面、补镜、时码字幕、授权凭证及 --清单 素材/清单.json。仅内部模拟可显式加 --演练。')
        核验(根/'素材',a.清单.removeprefix('素材/'),a.主题,False) if a.清单.startswith('素材/') else 需(False,'清单必须位于 素材/ 下')
    容量(任务区.parent/'隔离缓存')
    return 唯一目录(任务区,'任务'),a
def 运行(a):
    d,new=预备(a)
    需(d.is_dir(),'任务不存在')
    print('任务编号',d.name,flush=True)
    目录检查(d)
    with 规(d/'锁').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:执行图(d,new)
        except Exception as exc:
            写(d/('失败记录'+str(time.time_ns())+'.json'),{'任务':d.name,'时间':time.time(),'异常':str(exc)[:1200],'恢复条件':'任务、版本、素材和授权保持一致，已有状态有效且未超限。'})
            raise
def 执行图(d,a):
    版本=版本表();版号=摘要(版本)
    if a:
        if a.演练:
            (d/'演练输入').mkdir()
            审=准备(d/'演练输入',示例题,a.原背景)
        else:审=核验(根/'素材',a.清单[3:],a.主题,False)
        项={'编号':d.name,'主题':示例题 if a.演练 else a.主题,'请求':a.主题,'演练':a.演练,
            '清单':'清单.json' if a.演练 else a.清单[3:],'清单SHA256':审['清单SHA256'],'授权编号':审['授权']['授权编号'],
            '版本':版号,'用途':私用,'联网':False,'发布':False,'限额':限额,'故障演练':a.演练中断}
        写(d/'任务.json',项);写(d/'版本.json',版本)
    else:
        项=读(d/'任务.json')
        需(项['编号']==d.name and 读(d/'版本.json')==版本 and 项['版本']==版号 and 项['限额']==限额,'版本或任务变化，禁止复用')
        for n in ['检查点.sqlite','清单.sqlite']:需(规(d/n,d).is_file(),'缺检查点或原始清单')
    base=规(d/'演练输入' if 项['演练'] else 根/'素材')
    if not a:审=核验(base,项['清单'],项['主题'],项['演练'])
    需(项['清单SHA256']==审['清单SHA256'] and 项['用途']==私用 and not (项['发布'] or 项['联网']),'清单或范围改变')
    接口=图库.加载()
    接口.update({'总导演':{'inputs':'输入','output':'选题'},'素材管理':{'inputs':'分镜','output':'素材'}})
    def 连接():return sqlite3.connect(d/'清单.sqlite',timeout=10)
    mutex=threading.RLock()
    with closing(连接()) as db,db:
        if a:
            db.executescript('CREATE TABLE 规格(指纹 TEXT); CREATE TABLE 尝试(序 INTEGER PRIMARY KEY,角色 TEXT,次数 INT,开始 REAL,结束 REAL,状态 TEXT);CREATE TABLE 结果(角色 TEXT PRIMARY KEY,输入 TEXT,目录 TEXT,内容 TEXT,文件 TEXT);')
            db.execute('INSERT INTO 规格 VALUES(?)',(摘要(项),))
        需(db.execute('SELECT * FROM 规格').fetchall()==[(摘要(项),)],'任务参数改变')
        db.execute("UPDATE 尝试 SET 结束=?,状态='异常退出' WHERE 结束 IS NULL",(time.time(),))
    def 清单(path):
        return {str(f.relative_to(path)):指纹(规(f,path)) for f in sorted(path.rglob('*')) if f.is_file() and '打包' not in f.relative_to(path).parts}
    def 读回(row):
        role,inp,name,value,files=row
        path=规(d/name,d)
        需(清单(path)==json.loads(files),'已提交产物被改动 '+role)
        key=接口[role]['output']
        val=读(path/(key+'.json'))
        需(json.loads(value)==val,'清单内容不一致')
        return val
    def 查询():
        with closing(连接()) as db:return db.execute('SELECT * FROM 结果').fetchall(),db.execute('SELECT * FROM 尝试 ORDER BY 序').fetchall()
    for item in 查询()[0]:读回(item)
    def 任务(角):
        key=接口[角]['output']
        def call(state):
            上游={k:state[k] for k in 接口[角]['inputs'].split()}
            输入=摘要([项,上游,角])
            def 取件(k,name):
                allowed={'视频剪辑师':{'旁白':['旁白.wav']},'质量评估师':{'旁白':['旁白.wav'],'剪辑':['成片.mp4','主版.mp4','字幕.srt']}}
                需(name in allowed.get(角,{}).get(k,[]),'不允许读取')
                role=next(人 for 人,值 in 接口.items() if 值['output']==k)
                with closing(连接()) as db:row=db.execute('SELECT * FROM 结果 WHERE 角色=?',(role,)).fetchone()
                p=规(d/row[2]/name,d)
                需(指纹(p)==json.loads(row[4])[name],'上游摘要不符')
                return p
            while True:
                with mutex,closing(连接()) as db,db:
                    old=db.execute('SELECT * FROM 结果 WHERE 角色=?',(角,)).fetchone()
                    if old:
                        需(old[1]==输入,'上游变化')
                        return {key:读回(old)}
                    count,spent=db.execute('SELECT COUNT(*),coalesce(sum(coalesce(结束,?)-开始),0) FROM 尝试',(time.time(),)).fetchone()
                    nth=db.execute('SELECT COUNT(*) FROM 尝试 WHERE 角色=?',(角,)).fetchone()[0]+1
                    需(count<限额['执行次数'] and nth<=1+限额['每节点重试'] and spent<限额['累计节点秒'],'预算或重试耗尽')
                    容量(d)
                    num=db.execute("INSERT INTO 尝试(角色,次数,开始,状态) VALUES (?,?,?,'执行中')",(角,nth,time.time())).lastrowid
                step=f'{num:02}号{角}第{nth}次'
                print(step,flush=True)
                work=规(d/step,d)
                work.mkdir()
                try:
                    写(work/'交接.json',{'编号':项['编号'],'角色':角,'输入':上游,'输入指纹':输入,'输出字段':key})
                    ctx={'取件':取件,'审定':审,'输入区':base,'路径':项['清单'],'演练':项['演练']}
                    result=getattr(制作,角)(上游,work,ctx)
                    写(work/(key+'.json'),result)
                    容量(d)
                    stop=角=='视频剪辑师' and 项['故障演练'] and nth==1
                    with mutex,closing(连接()) as db,db:
                        db.execute('INSERT INTO 结果 VALUES(?,?,?,?,?)',(角,输入,step,json.dumps(result,ensure_ascii=False),json.dumps(清单(work))))
                        db.execute('UPDATE 尝试 SET 结束=?,状态=? WHERE 序=?',(time.time(),'提交后模拟中断' if stop else '成功',num))
                except Exception as exc:
                    with mutex,closing(连接()) as db,db:
                        db.execute("UPDATE 尝试 SET 结束=?,状态='失败' WHERE 序=?",(time.time(),num))
                    if isinstance(exc,原.短暂故障) and nth<=限额['每节点重试']:continue
                    raise
                if stop:raise RuntimeError('演练在剪辑提交后中断，请使用 --恢复 '+项['编号'])
                return {key:result}
        return call
    config={'configurable':{'thread_id':d.name},'max_concurrency':2,'recursion_limit':18}
    with SqliteSaver.from_conn_string(str(d/'检查点.sqlite')) as ck:
        engine=图库.建图(接口,任务).compile(checkpointer=ck)
        snap=engine.get_state(config)
        if not a:需(snap.values.get('输入')==项,'检查点规格不符')
        if a or snap.next:engine.invoke({'输入':项} if a else None,config,durability='sync')
        snap=engine.get_state(config)
        records,steps=查询()
        需(not snap.next and len(records)==11,'未完成')
        for row in records:需(读回(row)==snap.values[接口[row[0]]['output']],'检查点与清单冲突')
        q=snap.values['质检']
        需(q['通过'],'质量未通过 '+str([k for k,v in q['检查'].items() if not v]))
        需(核验(base,项['清单'],项['主题'],项['演练'])==审,'授权或素材变动')
        容量(d)
        需(sum(v[4]-v[3] for v in steps)<限额['累计节点秒'],'节点耗时超预算')
        folders={r[0]:r[2] for r in records}
        result={'任务':d.name,'主题':项['主题'],'状态':'内部演练，非真人' if 项['演练'] else '本地私用，待人工核权复审','通过':True,
           '版本':版号,'清单SHA256':项['清单SHA256'],'角色数':10,'执行记录':steps,'发布':False,'费用元':0,'人工总分':None,'音乐':None,
           '成片':folders['视频剪辑师']+'/成片.mp4','成片SHA256':snap.values['剪辑']['成片摘要'],'质检':q,'复盘':snap.values['复盘']}
        if (d/'交付.json').exists():需(读(d/'交付.json')==json.loads(json.dumps(result)),'交付记录被改动')
        else:写(d/'交付.json',result)
        print('技术通过，待人工复核',result['成片'],q['帧数'],q['秒数'])
