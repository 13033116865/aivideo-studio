"""读取两份演练原件，在独立目录中生成反例。不打开用户素材或生产任务数据库的写连接。"""
import sys,os,copy,sqlite3
from pathlib import Path
if os.environ.get('画中画隔离')!='启用' or Path.cwd()!=Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/画中画'):raise SystemExit('请从 自动复核.command 启动')
sys.path.insert(0,str(Path.cwd()/'程序'))
from 制作 import *
from 调度 import 预备
from types import SimpleNamespace
from contextlib import closing
g=任务区/'任务2fd2f9baa8d54c86af35c90c27a71c25'
b=任务区/'任务da2bb1afd8f14d1783785ddef6cb4216'
r=记录/'跨进程恢复d68cf9e032bc4c6ab6cde976faa80c50'
out=唯一目录(记录,'独立复核')
print(out.name,flush=True)
cases=[]
def 验(name,ok,note=''):
    cases.append({'检查':name,'通过':bool(ok),'观察':note})
    if not ok:print('未通过',name,note,flush=True)
def 拒(name,fn,match):
    try:fn()
    except (ValueError,PermissionError) as e:验(name,match in str(e),str(e))
    else:验(name,False,'意外接受')
def 文件夹(p):
    d=规(out/p,out);d.mkdir();return d
def 时长记录(d):
    p=读(d/'交付.json');q=读(d/'10号质量评估师第1次/质检.json')
    kind=读(d/'演练输入/清单.json')['背景']
    片=d/p['成片'];timeline=读(片.parent/'时间轴.json')
    验(kind+'生产版本',p['版本']==摘要(版本表()) and 读(d/'版本.json')==版本表(),p['版本'])
    验(kind+'质检',q==p['质检'] and q['通过'] and len(q['检查'])==22 and all(q['检查'].values()),q['检查'])
    验(kind+'指纹',指纹(片)==p['成片SHA256'],指纹(片))
    验(kind+'仅内部',p['人工总分'] is None and p['状态']=='内部演练，非真人' and not p['发布'] and p['费用元']==0 and not p['音乐'])
    D=探测(片);v,a=D['streams']
    验(kind+'音画参数',(v['width'],v['height'],v['avg_frame_rate'],v['codec_name'],a['codec_name'],a['sample_rate'])==(1920,1080,'24/1','h264','aac','48000') and Fraction(v['time_base'])*v['duration_ts']==Fraction(a['time_base'])*a['duration_ts']==Fraction(q['帧数'],24),[v['duration'],a['duration']])
    progress=执行(ff+['-nostats','-progress','pipe:1']+片源(片)+['-map','0:v','-map','0:a','-fps_mode','passthrough','-f','null','-'],超时=130).decode()
    rec=dict(s.split('=',1) for s in progress.splitlines() if '=' in s)
    验(kind+'声画完整解码',rec['progress']=='end' and int(rec['frame'])==q['帧数'] and int(rec['dup_frames'])==int(rec['drop_frames'])==0,rec)
    new=核验(d/'演练输入','清单.json',示例题,True)
    验(kind+'输入与字幕重检',new['镜头']==timeline['镜头'] and read_sub(片.parent/'字幕.srt',{'审定':new})==new['镜头'] and timeline['色键']==kind,new['色检'])
    验(kind+'主讲音轨',new['配置']['音轨']=='主讲' and q['包络相关']>.95 and q['媒体统计']['真峰']<-.5,q['包络相关'])
    验(kind+'重点色和运动',min(q['重点像素'])>150 and q['人物检查']['窗口逐帧平均变化']>.08,q['人物检查'])
    snapshots=[]
    for e in q['抽帧']:
        with Image.open(d/'10号质量评估师第1次'/e['截图']) as old:
            img=图帧(片,e['帧'])
            snapshots.append(对照图(img,old.convert('RGB')))
    验(kind+'逐镜复抽',len(snapshots)==7 and max(snapshots)==0,snapshots)
    db=规(d/'清单.sqlite')
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)) as cx:
        data=cx.execute('select 目录,文件 from 结果').fetchall()
    num=0
    for dirname,rows in data:
        for k,digest in json.loads(rows).items():
            需(指纹(规(d/dirname/k,d))==digest,'原任务产物变化')
            num+=1
    验(kind+'节点与文件登记',len(data)==11 and num>=34,num)
    审=读(d/'任务.json')
    验(kind+'未更改稳定技能',not p['复盘']['更新稳定技能'] and 审['用途']==私用 and not 审['联网'])
    return new
def 反例():
    case=文件夹('核权反例')
    demo=g/'演练输入'
    for n in ('讲解.mp4','讲解.srt','补镜.mp4'):shutil.copyfile(demo/n,case/n)
    conf=读(demo/'清单.json');cert=读(demo/'依据.json')
    def check(c=None,a=None,rename=False):
        u=copy.deepcopy(conf);u.update(c or {})
        auth=copy.deepcopy(cert);auth.update(a or {})
        写(case/'依据.json',auth)
        if not rename:u['凭证SHA256']=指纹(case/'依据.json')
        写(case/'清单.json',u)
        return 核验(case,'清单.json',示例题,True)
    拒('无料默认停止',lambda:预备(SimpleNamespace(主题=示例题,清单=None,恢复=None,演练=False,原背景=False,演练中断=False)),'缺料')
    拒('演练不可冒充实拍',lambda:核验(demo,'清单.json',示例题,False),'不得混用')
    拒('无授权文件',lambda:check({'授权凭证':'缺授权.json'}),'缺文件')
    for k,v in [('授权方',''),('声音主体',''),('人物主体',''),('授权编号',''),('已核权',False),('用途','商用'),('声音使用','播放'),('画面使用','未授权'),('画面发布','允许'),('声音发布','允许'),('字幕使用','不允许'),('外发',True),('无未授权音乐',False)]:
        拒(k+'不合规',lambda:check(a={k:v}),k)
    拒('凭证变更',lambda:check(a={'人物主体':'变更'},rename=True),'指纹不一致')
    拒('授权已过期',lambda:check(a={'截止日':'2000-01-01'}),'有效期')
    拒('指纹不符',lambda:check(a={'文件指纹':{**cert['文件指纹'],'讲解':'0'*64}}),'文件指纹不符')
    拒('越界',lambda:check({'授权凭证':'../依据.json'}),'相对路径')
    拒('远端路径',lambda:check({'授权凭证':'https://example.invalid/file'}),'相对路径')
    拒('缺讲解文件',lambda:check({'文件':{**conf['文件'],'讲解':'缺料.mp4'}}),'缺文件')
    拒('无补镜',lambda:check({'文件':{'字幕':'讲解.srt','讲解':'讲解.mp4'}}),'缺少必要素材')
    拒('旁白模式缺轨',lambda:check({'音轨':'旁白'}),'缺少必要素材')
    拒('增益超限',lambda:check({'增益分贝':{'主讲':1,'旁白':0}}),'增益范围')
    拒('无效画面位置',lambda:check({'位置':'中'}),'小窗')
    拒('低位人物遮挡字幕',lambda:遮挡({**版面('左'),'讲师':[112,354,480,640]}),'遮挡')
    拒('左右重叠',lambda:遮挡({**版面('右'),'讲师':[100,184,480,640]}),'遮挡')
    拒('字幕越界',lambda:遮挡({**版面('右'),'字幕':[110,924,1704,108]}),'越界')
    orig=(demo/'讲解.srt').read_text()
    for name,txt,err in [('超长字幕',orig.replace('同一根','很'*40),'过长'),('漏时码',orig.replace('00:00:00,000','00:00:00,500'),'连续'),('时间轴反向',orig.replace('00:00:00,000','00:00:12,000'),'连续')]:
        (case/'反例.srt').write_text(txt)
        拒(name,lambda:字幕表(case/'反例.srt',conf['重点'],6),err)
    拒('重点不在字幕',lambda:check({'重点':['不存在']+conf['重点'][1:]}),'重点词')
    拒('非绿幕强抠',lambda:色检(b/'演练输入/讲解.mp4','绿幕'),'绿幕覆盖不足')
    拒('绿幕误选普通',lambda:check({'背景':'原背景'}),'原背景模式')
    拒('开头错误插入补镜',lambda:check({'补镜序号':1}),'补镜位置')
    # 专门构造失效的实拍格式凭证，不给演练素材赋予真实人物身份。
    bad={**cert,'性质':'本人实拍授权','已核权':False}
    写(case/'未核权.json',bad)
    写(case/'实拍拒绝.json',{**conf,'性质':'本人实拍授权','授权凭证':'未核权.json','凭证SHA256':指纹(case/'未核权.json')})
    拒('实拍入口拒绝未核权',lambda:核验(case,'实拍拒绝.json',示例题,False),'已核权')
    huge=['1\n00:00:00,000 --> 00:00:10,000\n第一','2\n00:00:10,000 --> 00:00:20,000\n第二','3\n00:00:20,000 --> 00:00:30,000\n第三','4\n00:00:30,000 --> 00:00:40,000\n第四','5\n00:00:40,000 --> 00:00:49,000\n第五']
    (case/'时长超限.srt').write_text('\n\n'.join(huge))
    拒('49秒超预算',lambda:字幕表(case/'时长超限.srt',['第']*5,3),'48秒')
    验('左置合法',遮挡(版面('左')))
    验('右置合法',遮挡(版面('右')))
def 混合检验():
    base=文件夹('内部双轨')
    for name in ['讲解.mp4','讲解.srt','补镜.mp4','旁白.wav']:shutil.copyfile(b/'演练输入'/name,base/name)
    cfg=读(b/'演练输入/清单.json')
    auth=读(b/'演练输入/依据.json')
    cfg['文件']['旁白']='旁白.wav'
    auth['文件指纹']['旁白']=指纹(base/'旁白.wav')
    写(base/'依据.json',auth)
    cfg['凭证SHA256']=指纹(base/'依据.json')
    def track(k,db):
        cfg.update(音轨=k,增益分贝={'主讲':-6,'旁白':db})
        写(base/'清单.json',cfg)
        a=核验(base,'清单.json',示例题,True)
        dest=文件夹(k+str(abs(db)))
        c={'审定':a,'输入区':base}
        val=音频导演({'素材':素材管理({},dest,c)},dest,c)
        pcm=np.frombuffer(执行(ff+片源(dest/'旁白.wav')+['-f','f32le','-']),dtype='<f4')
        验(k+str(db)+'轨长',len(pcm)==val['采样数']==a['总帧']*2000)
        return pcm
    loud=track('旁白',-3)
    soft=track('旁白',-15)
    both=track('混合',-15)
    验('旁白增益差12分贝',abs(20*math.log10(np.linalg.norm(loud)/np.linalg.norm(soft))-12)<.01)
    验('混合中存在主讲声',float(np.std(both-soft))>.005)
def 独立主画面():
    # 纯内部已核准素材复用。测试外部主画面端口和左右相反的版式，不登记为真人。
    work=文件夹('主画面接入演练')
    基=b/'演练输入'
    cfg=读(b/'09号视频剪辑师第1次/时间轴.json')
    cfg.update(演练=False,布局=版面('左'),主题='内部端口测试，非真人')
    # 采用六秒区间，独立小窗、主画面和覆盖区均取本项目原创片段。
    cfg['镜头']=[{'首帧':0,'帧数':48,'补镜':False},{'首帧':48,'帧数':48,'补镜':True},{'首帧':96,'帧数':48,'补镜':False}]
    cfg['总帧']=144
    执行(ff+['-f','lavfi','-i','color=0x102a39:size=1920x1080:r=24:d=6','-threads','2','-c:v','libx264',work/'主版.mp4'])
    main=work/'主画面.mp4'
    执行(ff+片源(b/'09号视频剪辑师第1次/主版.mp4')+['-t','6','-vf','crop=1152:648:100:176','-threads','2','-c:v','libx264',main])
    host=work/'普通讲师.mp4'
    执行(ff+片源(基/'讲解.mp4')+['-t','6','-an','-threads','2','-c:v','libx264',host])
    film=work/'内部非真人测试.mp4'
    合成(cfg,{'讲解':host,'主画面':main,'补镜':基/'补镜.mp4'},基/'旁白.wav',work,film)
    times=[47,48,95,96];errs=[]
    for f in times:
        img=图帧(film,f);reg=img.crop((668,176,1820,824))
        ref=图帧(基/'补镜.mp4',f-48) if 48<=f<96 else 图帧(main,f)
        errs.append(对照图(reg,ref))
        errs.append(对照图(img.crop((112,184,592,824)),图帧(host,f)))
    验('独立主画面、左置普通讲师与补镜边界像素',max(errs)<6,errs)
    验('端口测试时长',int(探测(film)['streams'][0]['nb_frames'])==144)
def main():
    try:
        for t in [g,b]:时长记录(t)
        res=读(r/'恢复报告.json')
        验('中断后重新启动',res['通过'] and res['首次恢复']['返回码']==0 and '质' in res['首次恢复']['输出'])
        验('未重复剪辑',res['恢复前']==res['首次恢复']['剪辑输出']==res['重复恢复']['剪辑输出'])
        launch=lambda event:re.findall(r'^\d+号[^/\n]+第\d+次$',event,re.M)
        验('启动行检测正负对照',launch('09号视频剪辑师第2次\n通过 09号视频剪辑师第1次/成片.mp4\n')==['09号视频剪辑师第2次'])
        验('首次恢复只启动质检和复盘',launch(res['首次恢复']['输出'])==['10号质量评估师第1次','11号复盘第1次'])
        with closing(sqlite3.connect((g/'清单.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
            rows=db.execute('SELECT 角色,次数,状态 FROM 尝试 ORDER BY 序').fetchall()
        验('重复恢复无节点重做',not launch(res['重复恢复']['输出']) and res['重复恢复']['返回码']==0 and len(rows)==len(set(row[0] for row in rows))==11 and all(row[1]==1 for row in rows) and rows[8]==('视频剪辑师',1,'提交后模拟中断'),rows)
        反例()
        混合检验()
        独立主画面()
    except Exception as e:
        验('未预期异常',False,str(e))
        raise
    finally:
        num=sum(x['通过'] for x in cases)
        写(out/'自动测试报告.json',{'时间':datetime.datetime.now().astimezone().isoformat(),'版本':摘要(版本表()),'复核脚本':指纹(Path(__file__)),'对象':[g.name,b.name],'通过数':num,'总数':len(cases),'检查':cases})
        (out/'自动测试报告.md').write_text('# 画中画独立复核\n\n内部原创图形，无真人或人工评分。通过 '+str(num)+' / '+str(len(cases))+' 项。\n\n| 检查 | 结果 |\n|---|---|\n'+''.join('| '+x['检查']+' | '+('通过' if x['通过'] else '失败')+' |\n' for x in cases))
        print(out,num,len(cases),flush=True)
    if num!=len(cases):raise SystemExit(1)
main()
