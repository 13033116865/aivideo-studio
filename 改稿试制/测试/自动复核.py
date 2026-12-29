"""对指定内部试制案例作二次独立复核。没有原稿写操作，不请求新的全片生产。"""
from pathlib import Path
import os,sys,json,hashlib,subprocess,copy,uuid,math,re,wave
from datetime import datetime
from fractions import Fraction
import numpy as np
import shutil
from unittest.mock import patch
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parents[1]
R=D.parent;T=D/'测试'
sys.path[:0]=[str(D/'程序'),str(R/'工作台升级/程序')]
import 核准 as g
import 出样 as app
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(v,why):
    if not v:raise ValueError(why)
def encode(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def media(*cmd):
    return subprocess.check_output([str(z) for z in cmd],timeout=90,stdin=subprocess.DEVNULL)
def backend(x):
    return subprocess.run(['/bin/zsh','-f','改稿试制/运行.command'],cwd=R,input=x if type(x)==bytes else encode(x),
        capture_output=True,env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'zh_CN.UTF-8','PYTHONDONTWRITEBYTECODE':'1'},timeout=20)
def main():
    p=read(T/'内部改稿.json')
    task='任务'+hashlib.sha256(encode([p['id'],p['binding'],p['version']])).hexdigest()[:32]
    d=D/'试制任务'/task
    require(d.resolve()==d and (d/'交付.json').is_file(),'案例未就绪，不触发制作')
    out=T/('复核'+datetime.now().strftime('%Y%m%d日%H%M%S时')+uuid.uuid4().hex[:6]);out.mkdir()
    rows=[];details={}
    def case(name,good,msg=''):
        rows.append({'项目':name,'通过':bool(good),'说明':msg})
        if not good:print('失败',name,msg)
    def reject(name,fn):
        try:fn()
        except (g.停止,ValueError) as e:case(name,True,str(e));return
        case(name,False,'错误放行')
    a=read(d/'交付.json');q=read(d/'质检.json');c=read(d/'时间轴.json')
    raw=(T/'成功标准输出.log').read_bytes();reply=app.read_receipt(raw,p)
    v=d/'成片.mp4'
    case('工作台任务号与路径',reply['任务']==task and reply['成片']==str(v.relative_to(R)) and sha(v)==reply['摘要'])
    case('机器协议仅一行三键',set(reply)=={'任务','成片','摘要'} and raw.count(b'\n')==1 and not (T/'成功错误输出.log').read_bytes())
    case('草稿与交付快照',a['草稿']==read(d/'草稿.json')==p)
    case('不继承事实与正式评分',a['人工总分'] is a['人工评价'] is None and a['发布'] is a['自动发布'] is a['外发'] is a['事实已核实'] is False and a['费用元']==0)
    case('清单中每份文件摘要',all(sha(d/k)==h for k,h in a['文件'].items()),str(len(a['文件']))+' 份')
    case('原件保护',all(sha(R/k)==h for k,h in read(D/'资料/原件锁.json').items()),'21 份')
    try:
        app.Engine(None).verify_backend()
        case('联调后端指纹',read(R/'工作台升级/程序/后端指纹.json')=={'改稿试制/'+k:h for k,h in a['程序版本']['程序'].items()})
    except ValueError as err:case('联调后端指纹',False,str(err))
    b,data=app.inspect(reply,p)
    case('工作台真实验收函数',b==v.read_bytes() and data['frames']==q['帧数'] and data['lock']==sha(d/'交付.json'))
    details['工作台验收代码']=sha(R/'工作台升级/程序/出样.py')
    reject('工作台拒绝回执路径改写',lambda:app.read_receipt(encode({**reply,'成片':'../成片.mp4'}),p))
    reject('工作台拒绝篡改摘要',lambda:app.inspect({**reply,'摘要':'0'*64},p))
    reject('工作台拒绝绑定到另一版本',lambda:app.inspect(reply,{**p,'version':2}))
    reject('工作台拒绝交付锁不符',lambda:app.inspect(reply,p,lock='a'*64))
    old=read(g.原片/'时间轴.json')
    orig=[[m['口播'],m['字幕']['text']] for m in old['镜头']]
    before={str(f):(sha(f),f.stat().st_mtime_ns) for f in d.rglob('*') if f.is_file()}
    z=backend(p)
    (out/'重复请求回执.log').write_bytes(z.stdout)
    case('同版重复只返回原有任务',z.returncode==0 and not z.stderr and z.stdout==raw and all((sha(Path(f)),Path(f).stat().st_mtime_ns)==x for f,x in before.items()))
    invalid=[('空输入',b''),('非法编码',b'\xff'),('拼接两个对象',raw+raw),('同名字段',b'{"id":1,"id":2}'),('超过输入上限',b'a'*16385),
        ('伪造路径',{**p,'path':'/tmp/xx'}),('任务号穿越',{**p,'id':'../'}),('跨专题',{**p,'film':'989dc4a9'}),
        ('复核不足',{**p,'approved':2}),('批准值布尔',{**p,'approved':True}),('旧修订号',{**p,'rev':4}),('空版本',{**p,'version':0}),
        ('版本为布尔',{**p,'version':True}),('版本为小数',{**p,'version':1.0}),('超版本',{**p,'version':101}),
        ('同修订不同复核',{**p,'approved':4}),('镜数不符',{**p,'lines':p['lines'][:-1]}),('未改稿',{**p,'lines':orig})]
    for i in range(4):
        tmp=copy.deepcopy(p);tmp['binding'][i]='变更';invalid.append((f'绑定字段{i+1}变化',tmp))
    for label,s,j in [('敏感词','我的手机号码。',0),('网址','参阅 https://example.invalid',1),('热键标记','[[一段声音]]',0),('超长口播','本'*41,0),
       ('超长字幕','字'*31,1),('换行','四季\n季节',1),('长数字','示意数字123456789',0),('仅改标点','北半球过夏天时，南半球却在过冬！',1),
       ('同版不同稿','地轴方向近似不变。',0)]:
        tmp=copy.deepcopy(p)
        if label=='仅改标点':tmp['lines']=copy.deepcopy(orig)
        tmp['lines'][0][j]=s
        invalid.append((label,tmp))
    tmp=copy.deepcopy(p)
    for line in tmp['lines']:line[0]='地球绕太阳公转。'*4
    invalid.append(('总长超限',tmp))
    # 此处仅提交已知的非法输入，均应在任何媒体调用前停止。
    for name,x in invalid:
        z=backend(x);err=z.stderr.decode().strip()
        case(name,z.returncode==2 and not z.stdout and len(err.splitlines())==1 and '正在试制' not in err and bool(re.search('[一-鿿]',err)),err)
    reject('恢复旧脚本版本',lambda:g.版本检查(p,{'版本':2,'修订':6}))
    reject('空间预算不足',lambda:g.预算(g.上限,10**11,0))
    reject('卷余量不足',lambda:g.预算(0,500,0))
    # 使用本次报告下的测试状态副本，不读写工作台的真实草稿目录。
    mirror=out/'模拟状态'
    state=mirror/'工作台升级/个人草稿/项目状态.json';state.parent.mkdir(parents=True)
    snapshot={k:p[k] for k in ('id','film','binding','rev','approved')}
    snapshot['versions']=[{'lines':p['lines']}]
    state.write_bytes(encode({'format':1,'items':{p['id']:snapshot}}))
    with patch.object(g,'项目',mirror):
        case('隔离状态匹配当前七字段',g.工作台核对(p) is None)
        for k,vv in [('version',2),('rev',6),('lines',orig),('approved',4),('binding',p['binding'][:-1])]:
            reject('隔离状态拒绝变更'+k,lambda:g.工作台核对({**p,k:vv}))
    case('只改首镜两项',p['lines'][0]==['北半球是夏天，南半球却是冬天。']*2 and orig[0]!=p['lines'][0] and orig[1:]==p['lines'][1:])
    case('实际口播和字幕逐项相符',[[m['口播'],m['字幕']['text']] for m in c['镜头']]==p['lines'])
    # 独立读取十份语音并重新计算去静音边界、归一化和整帧长度。
    with wave.open(str(d/'旁白.wav')) as w:
        pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
        case('原始波形格式',w.getframerate()==48000 and w.getnchannels()==1 and w.getsampwidth()==2)
    timings=[];new=0;lines=[]
    def stamp(n):
        m=round(n*1000/24)
        return f'00:{m//60000:02d}:{m//1000%60:02d},{m%1000:03d}'
    for i,m in enumerate(c['镜头']):
        f=d/f'旁白{i+1}.aiff'
        arr=np.frombuffer(media('ffmpeg','-nostdin','-v','error','-threads','1','-i',f,'-ac','1','-ar','48000','-f','f32le','-'),dtype='<f4')
        active=np.flatnonzero(abs(arr)>.005)
        cut=arr[max(0,active[0]-2400):active[-1]+4800]
        count=math.ceil(len(cut)/2000)+10+6*(i in (3,7))
        samples=pcm[new*2000:(new+count)*2000]
        reference=np.zeros(count*2000);reference[6000:6000+len(cut)]=cut*(.68/max(abs(cut).max(),.1))
        case(f'第{i+1}镜重算PCM及帧数',len(active)>500 and np.array_equal(samples,(reference*32767).astype('<i2')) and m['首帧']==new and m['帧数']==count)
        timings.append({'镜':i+1,'解码采样数':len(arr),'裁静音后采样数':len(cut),'首帧':new,'帧数':count,'原帧数':old['镜头'][i]['帧数']})
        lines.append(f'{i+1}\n{stamp(new)} --> {stamp(new+count)}\n'+p['lines'][i][1])
        new+=count
    details['逐镜实测']=timings
    case('首句真实变化',sha(d/'旁白1.aiff')!=sha(g.源/'09号音频导演第1次/旁白1.aiff') and timings[0]['帧数']!=timings[0]['原帧数'])
    case('十镜新时轴与总采样',new==c['总帧']==q['帧数']==a['帧数'] and len(pcm)==new*2000 and new!=old['总帧'])
    case('另存SRT逐毫秒复算',(d/'字幕.srt').read_text()=='\n\n'.join(lines)+'\n')
    meta=json.loads(media('ffprobe','-threads','1','-v','error','-show_streams','-show_format','-of','json',v))
    vs,au=meta['streams']
    case('横版与两条轨',vs['width']==1920 and vs['height']==1080 and vs['avg_frame_rate']=='24/1' and vs['codec_name']=='h264' and vs['pix_fmt']=='yuv420p' and au['codec_name']=='aac' and au['sample_rate']=='48000')
    case('声画精确同起同止',all(Fraction(i['start_time'])==0 and i['duration_ts']*Fraction(i['time_base'])==Fraction(new,24) for i in [vs,au]))
    frames=json.loads(media('ffprobe','-v','error','-threads','1','-select_streams','v','-show_entries','frame=pts,duration','-of','json',v))['frames']
    case('逐帧呈现时间',len(frames)==new and all(x['pts']==i*3750 and x['duration']==3750 for i,x in enumerate(frames)) and vs['time_base']=='1/90000')
    def packets(f,fields):
        return json.loads(media('ffprobe','-v','error','-threads','1','-select_streams','a','-show_entries',fields,'-of','json',f))['packets']
    old_fields='packet=pts,duration';new_fields=old_fields+':packet_side_data=skip_samples'
    starts={}
    for label,src in [('定版',g.原片/'成片.mp4'),('试制',v)]:
        omitted=packets(src,old_fields);pack=packets(src,new_fields)
        starts[label]={old_fields:omitted[:2],new_fields:pack[:2],'末包':pack[-1]}
        case(label+'首包查询对照',not any('skip_samples' in x for x in omitted[0].get('side_data_list',[])) and
             pack[0]['pts']==-1024 and pack[0]['side_data_list']==[{'skip_samples':1024}] and pack[1]['pts']==0)
    (out/'首包结构对照.json').write_text(json.dumps(starts,ensure_ascii=False,indent=2))
    ts=read(d/'时间戳.json')
    case('全片音频包与落盘时码',ts['音频首包跳过采样']==[1024] and ts['音频']==[[t['pts'],t['duration']] for t in pack]
         and all(t['duration']>0 and t['pts']+t['duration']==u['pts'] for t,u in zip(pack,pack[1:]))
         and pack[-1]['pts']+pack[-1]['duration']==len(pcm) and au['time_base']=='1/48000',str(len(pack))+' 包')
    # 只在此测试进程内替换探针读数。沿用真实解码结果，让实际生产验片逻辑复判异常。
    sys.path.insert(0,str(g.库))
    import 制作 as make,成片检查 as chk
    for name,change in [('首包缺跳过量',lambda x:x[0].pop('side_data_list')),('首包跳过量错误',lambda x:x[0]['side_data_list'][0].update(skip_samples=0)),
                        ('音频中段断开',lambda x:x[70].update(pts=x[70]['pts']+1))]:
        faulty=copy.deepcopy(pack);change(faulty)
        e=out/name;e.mkdir()
        for f in [d/'媒体参数.json',d/'冻结记录.json',*d.glob('抽帧*.png')]:shutil.copyfile(f,e/f.name)
        with patch.object(chk,'分析',return_value=copy.deepcopy(q)),patch.object(make,'运行',side_effect=[encode({'frames':frames}),encode({'packets':faulty})]):
            bad=make.验片(p,c,d,e)
        case('模拟探针异常拒收'+name,bad['检查']['逐包音频时码'] is False and bad['通过'] is False)
        for f in e.glob('抽帧*.png'):f.unlink()
    cmd=['ffmpeg','-nostdin','-nostats','-hide_banner','-xerror','-threads','1','-filter_threads','1','-i',v,'-map','0:v','-map','0:a',
         '-vf','blackdetect=d=0.08:pic_th=0.98:pix_th=0.028,freezedetect=n=-60dB:d=2.5',
         '-af','silencedetect=noise=-48dB:d=0.85,ebur128=peak=true','-f','null','-']
    with (out/'解码复核.log').open('xb') as f:subprocess.run(cmd,stderr=f,stdout=subprocess.DEVNULL,timeout=120,check=True)
    log=(out/'解码复核.log').read_text(errors='replace')
    case('无黑屏冻结',not any(k in log for k in ['black_start:','freeze_start:']))
    loud=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',log)[-1]);peak=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',log)[-1])
    case('响度真峰与静音',-22<=loud<=-13 and peak<-.5 and max([float(x) for x in re.findall(r'silence_duration: ([\d.]+)',log)],default=0)<1.65)
    details.update({'秒数':new/24,'采样数':len(pcm),'响度':loud,'真峰':peak})
    marks=read(d/'排版.json')
    case('十镜头中尾字幕位置',[m['帧'] for m in marks]==[z['首帧']+j for z in c['镜头'] for j in [0,z['帧数']//2,z['帧数']-1]] and all(m['左']>=108 and m['宽']<=1704 and m['行数']==1 for m in marks))
    # 本案例十段字幕互异。以十个中帧字幕的亮字形为模板，逐帧寻找最相似者，排查切换早晚一帧。
    subs=np.frombuffer(media('ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1','-i',v,'-an',
        '-vf','crop=1920:96:0:920,scale=960:48:flags=area,format=gray','-threads:v','1','-f','rawvideo','-'),np.uint8).reshape(new,48,960)
    masks=subs>140
    refs=[masks[m['首帧']+m['帧数']//2] for m in c['镜头']]
    count=masks.sum(axis=(1,2));scores=np.array([2*(masks&r).sum(axis=(1,2))/(count+r.sum()) for r in refs])
    target=np.repeat(np.arange(10),[m['帧数'] for m in c['镜头']])
    wrong=np.flatnonzero(scores.argmax(axis=0)!=target).tolist()
    lowest=float(scores[target,np.arange(new)].min())
    ys,xs=np.nonzero(masks.any(axis=0))
    box=[int(xs.min())*2,920+int(ys.min())*2,2+int(xs.max())*2,922+int(ys.max())*2]
    case('逐帧字幕匹配及切点',not wrong and lowest>.85,f'{new} 帧，最小 Dice {lowest:.4f}，错配 {len(wrong)} 帧')
    case('解码字幕亮字像素边界',box[0]>=108 and box[2]<=1812 and box[1]>=925 and box[3]<=1010,str(box))
    details['字幕亮字']={'所有镜头并集边界':box,'错配帧':wrong,'最小Dice':lowest}
    contact=Image.new('RGB',(1656,10*82+58),'#06131c')
    draw=ImageDraw.Draw(contact);font=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',22)
    draw.text((18,12),'内部审片版   /   各镜实际首帧与末帧字幕   ·   帧号从 0 开始',font=font,fill='#ffc86a')
    for i,m in enumerate(c['镜头']):
        for j,k in enumerate([m['首帧'],m['首帧']+m['帧数']-1]):
            x,y=j*828,i*82+58
            draw.text((x+16,y+11),str(k),font=font,fill='#abcdde')
            contact.paste(Image.fromarray(subs[k]).resize((744,37),Image.Resampling.LANCZOS),(x+78,y+8))
    contact.save(out/'十镜首末字幕.jpg',quality=95)
    case('生产技术检查',q['通过'] and all(q['检查'].values()) and q['包络相关']>.87)
    case('单路双击实测',(T/'并发退出码.txt').read_text().strip()=='2' and '正在试制' in (T/'并发错误输出.log').read_text() and not (T/'并发标准输出.log').read_bytes())
    bad=out/'内部黑场静音负例';bad.mkdir()
    movie=bad/'内部负例.mp4'
    media('ffmpeg','-nostdin','-hide_banner','-v','error','-nostats','-filter_threads','1','-threads','1','-f','lavfi','-i',
          'color=c=black:s=1920x1080:r=24:d=6,drawbox=x=0:y=0:w=iw:h=ih:color=0x19344a:t=fill:enable=gte(t\\,3)',
          '-f','lavfi','-i','anullsrc=r=48000:cl=mono:d=6','-c:v','libx264','-threads:v','1','-preset','ultrafast','-c:a','aac','-n',movie)
    # 真实六秒负例。前三秒全黑，切为深蓝定格到片尾，音轨全静音。
    with patch.object(chk,'执行',make.运行),patch.object(chk,'写',g.写):
        badq=chk.分析(movie,d/'旁白.wav',bad,[{'首帧':0,'帧数':144,'字幕':{'startMs':0,'endMs':6000,'text':'内部负例'},'文案':'内部负例'}],144)
    g.写(bad/'复核.json',badq)
    case('真实黑场与冻结拒收',not badq['通过'] and not badq['检查']['黑场'] and badq['媒体统计']['冻结次数']>=1)
    case('真实静音与无字幕拒收',not any(badq['检查'][k] for k in ['静音','响度','字幕区域有字','旁白对齐']))
    ev=read(bad/'冻结记录.json')
    case('实测完整冻结起止与持续时间',ev['解码完整'] and ev['次数']==2 and ev['事件'][0]=={'起始秒':0,'结束秒':3,'持续秒':3,'状态':'已结束'},str(ev['事件'][:1]))
    case('实测片尾冻结保留未完结状态',ev['次数']==2 and ev['事件'][1]=={'起始秒':3,'结束秒':None,'持续秒':None,'状态':'未完结'},str(ev['事件'][1:]))
    case('正常片冻结记录与原始日志对应',read(d/'冻结记录.json')==make.冻结记录((d/'完整解码.log').read_bytes(),True)
        and not read(d/'冻结记录.json')['事件'] and not read(d/'冻结记录.json')['未匹配行'])
    details.update({'任务':task,'通过':sum(t['通过'] for t in rows),'总数':len(rows),'项目':rows,'复验脚本':sha(Path(__file__))})
    (out/'结果.json').write_text(json.dumps(details,ensure_ascii=False,indent=2))
    report=['# 四季审片试制自动复核',f'\n内部测试。通过 {details["通过"]}/{len(rows)}。模拟本机复核字段，不计人评。\n',
       '| 项目 | 状态 | 证据或预期拒绝原因 |','|---|---|---|']
    for t in rows:report.append('| '+t['项目']+' | '+('通过' if t['通过'] else '未通过')+' | '+t['说明']+' |')
    (out/'自动测试报告.md').write_text('\n'.join(report)+'\n')
    print(out,details['通过'],len(rows))
    return int(not all(t['通过'] for t in rows))
if __name__=='__main__':sys.exit(main())
