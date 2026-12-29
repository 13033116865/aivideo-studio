from 基础 import *
from fractions import Fraction
授权项={'用途':私用,'被授权方':'本人','画面使用':'仅本机剪辑合成','声音使用':'仅本机剪辑合成','字幕使用':'仅本机剪辑合成','画面发布':'禁止','声音发布':'禁止','外发':False,'商用':False,'已核权':True,'无未授权音乐':True}
def 非空(s,n=64):
    return type(s)==str and 1<=len(s)<=n and s==s.strip() and s.isprintable() and s not in ('未知','无','待定','未提供','待核','待填','匿名','本人待填')
def 字幕表(p,要点,插):
    需(p.stat().st_size<=64000,'字幕过大')
    def 时(t):
        a,b,c,d=map(int,re.fullmatch(r'(00):([0-5]\d):([0-5]\d),(\d{3})',t).groups())
        return round(((b*60+c)*1000+d)*.024)
    blocks=p.read_text('utf-8-sig').strip().split('\n\n')
    需(type(要点)==list and 3<=len(blocks)==len(要点)<=16,'每镜一条字幕和一个重点，共 3 至 16 镜')
    需(type(插)==int and 2<=插<len(blocks),'补镜位置须在两个主镜之间')
    out=[];last=0
    for i,b in enumerate(blocks):
        lines=b.splitlines()
        需(len(lines)==3 and lines[0]==str(i+1),'SRT 须顺序编号、单行文字')
        try:start,end=map(时,lines[1].split(' --> '))
        except Exception:raise ValueError('SRT 时间码不合法')
        txt=lines[2];key=要点[i]
        需(start==last and 24<=end-start<=240 and end<=上限,'时码须从零连续，每条 1–10 秒且总长不超过48秒')
        需(非空(txt,29) and not re.search(r'[<>]',txt) and 非空(key,10) and key in txt,'字幕过长、含标记或重点词缺失')
        需(len(txt)*24/(end-start)<=11,'字幕阅读速度过快')
        out.append({'序':i,'首帧':start,'帧数':end-start,'文案':txt,'重点':key,'补镜':i+1==插,
        '字幕':{'text':txt,'startMs':round(start*1000/24),'endMs':round(end*1000/24),'timestampMs':None,'confidence':None}})
        last=end
    return out,last
def 版面(位置):
    需(位置 in ('左','右'),'小窗只支持左或右')
    return {'主画面':[100 if 位置=='右' else 668,176,1152,648],
    '讲师':[1328 if 位置=='右' else 112,184,480,640],'字幕':[108,904,1704,104]}
def 遮挡(box):
    需(set(box)=={'主画面','讲师','字幕'},'缺少区域')
    for k,(x,y,w,h) in box.items():
        需(x>=80 and y>=100 and w>0 and h>0 and x+w<=1840 and y+h<=1010,'区域越界')
        for j,(a,b,c,d) in box.items():
            if k!=j:需(x+w+24<=a or a+c+24<=x or y+h+24<=b or b+d+24<=y,'主画面、人物或字幕遮挡')
    return True
def 色检(p,模式):
    取=执行(ff+片源(p)+['-an','-vf','fps=2,scale=96:96:flags=area,format=rgb24','-frames:v','98','-f','rawvideo','-'])
    图=np.frombuffer(取,np.uint8).reshape(-1,96,96,3).astype(float)
    需(len(图)>0,'讲解视频无有效帧')
    距=np.linalg.norm(图-[0,255,0],axis=-1)/441.673
    绿=(距<.25).mean(axis=(1,2))
    if 模式=='绿幕':需(绿.min()>.15 and 绿.max()<.95,'绿幕覆盖不足或无人形前景，拒绝抠像')
    else:需(绿.mean()<.35,'原背景模式疑似大面积绿幕，需核对选项')
    return {'样本':len(绿),'最小绿占比':round(float(绿.min()),4),'最大绿占比':round(float(绿.max()),4)}
def 核验(base,路径,题,演练):
    p=本地(base,路径)
    需(p.suffix=='.json','清单必须为 JSON')
    conf=读(p)
    需(set(conf)=={'主题','性质','文件','授权凭证','凭证SHA256','背景','位置','音轨','增益分贝','重点','补镜序号'},'清单字段不完整或含未允许字段')
    需(conf['主题']==题 and 非空(题,24),'清单主题不符或标题超过24字')
    需(conf['性质']==('内部演练' if 演练 else '本人实拍授权'),'演练与实拍不得混用')
    cert=本地(base,conf['授权凭证'])
    需(cert.suffix=='.json' and cert!=p and 指纹(cert)==conf['凭证SHA256'],'缺少独立凭证或指纹不一致')
    right=读(cert)
    需(set(right)==set(授权项)|{'授权方','人物主体','声音主体','授权编号','生效日','截止日','主题','性质','文件指纹'},'凭证字段不完整或多余')
    for k,v in 授权项.items():
        需(type(right[k])==type(v) and right[k]==v,'授权范围不合规 '+k)
    for k in ('授权方','人物主体','声音主体','授权编号'):需(非空(right[k]),'缺授权身份 '+k)
    需(right['主题']==题 and right['性质']==conf['性质'],'凭证不对应主题或性质')
    需(datetime.date.fromisoformat(right['生效日'])<=datetime.date.today()<=datetime.date.fromisoformat(right['截止日']),'授权不在有效期')
    需(conf['背景'] in ('原背景','绿幕') and conf['音轨'] in ('主讲','旁白','混合'),'背景或音轨选项无效')
    box=版面(conf['位置']);遮挡(box)
    gains=conf['增益分贝']
    需(type(gains)==dict and set(gains)=={'主讲','旁白'} and all(type(x) in (float,int) and -36<=x<=0 for x in gains.values()),'轨道增益范围为 -36 到 0 dB')
    needed={'讲解','字幕','补镜'}|({'主画面'} if not 演练 else set())|({'旁白'} if conf['音轨']!='主讲' else set())
    需(set(conf['文件'])==needed==set(right['文件指纹']),'缺少必要素材、音轨或授权摘要')
    files={};total=0
    for k,n in conf['文件'].items():
        src=本地(base,n)
        需(src.suffix=={'字幕':'.srt','旁白':'.wav'}.get(k,'.mp4') and src not in files.values(),'文件类型不对或重复素材')
        total+=src.stat().st_size
        需(0<src.stat().st_size and total<=260000000,'素材为空或超过260 MB')
        需(指纹(src)==right['文件指纹'][k],'文件指纹不符 '+k)
        files[k]=src
    scenes,frames=字幕表(files['字幕'],conf['重点'],conf['补镜序号'])
    report={}
    for k,src in files.items():
        if k=='字幕':continue
        info=探测(src)
        vs=[s for s in info['streams'] if s['codec_type']=='video']
        au=[s for s in info['streams'] if s['codec_type']=='audio']
        需(len(info['streams'])==len(vs)+len(au) and len(au)<=1,'不接受附加流')
        if k!='旁白':
            需(len(vs)==1,'必须单一视频轨')
            v=vs[0];rate=Fraction(v['avg_frame_rate'])
            需(v['codec_name'] in ('h264','hevc') and max(v['width'],v['height'])<=2160 and min(v['width'],v['height'])>=240 and 12<=rate<=60,'视频应为 H.264 或 HEVC，短边至少240，长边至多2160，12–60 fps')
            需(not any(a.get('rotation',0) for a in v.get('side_data_list',[])) and v.get('sample_aspect_ratio','1:1')=='1:1','先转正方向或使用方形像素')
            need=scenes[conf['补镜序号']-1]['帧数'] if k=='补镜' else frames
            需(need/24-.002<=float(v['duration'])<=60 and abs(float(v.get('start_time',0)))<.045,'视频长度不足、起始偏移或超限 '+k)
            if k=='讲解':需(abs(float(v['duration'])-frames/24)<.045,'字幕尾与主讲视频时长不符')
        if k=='旁白' or (k=='讲解' and conf['音轨']!='旁白'):
            需(len(au)==1 and abs(float(au[0]['duration'])-frames/24)<.045 and abs(float(au[0].get('start_time',0)))<.025,'缺少同步主讲音轨或旁白')
        report[k]=[s.get('codec_name') for s in info['streams']]
    return {'配置':conf,'清单SHA256':指纹(p),'授权':right,'镜头':scenes,'总帧':frames,'布局':box,'媒体':report,'色检':色检(files['讲解'],conf['背景'])}
def 导出字幕(镜,p):
    p.write_text('\n\n'.join(f"{i+1}\n{时间(m['字幕']['startMs'])} --> {时间(m['字幕']['endMs'])}\n{m['字幕']['text']}" for i,m in enumerate(镜))+'\n')
