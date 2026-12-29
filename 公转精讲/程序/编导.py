"""仅本题的原创新稿与只读取证。"""
from pathlib import Path
import os, sys, re, hashlib, json, wave, time, math, subprocess
from decimal import Decimal as D
from datetime import datetime
import numpy as np
根=Path(__file__).resolve().parents[1]
库=根.parent
旧='任务7bd4d45b0ba560aeb09d409b421805b6'
原片=库/'星球动画/制作任务'/旧
原研=库/'自主选题/制作任务'/旧
快照=库/'自主选题/资料快照/定版'
星库=库/'星球动画/程序'
sys.path.insert(0,str(星库))
from 合成 import 调用,转码,字幕,时码
from 核对 import 需,指纹,读数
def 读(p):return json.loads(p.read_text(encoding='utf-8'))
def 存(p,s):
    with p.open('x',encoding='utf-8') as f:
        json.dump(s,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
def 时间():return datetime.now().astimezone().isoformat(timespec='seconds')
def 核算():
    研=读(原研/'研究.json')
    旧档=读(原片/'交付.json')
    清单=读(快照/'清单.json')
    需(指纹(快照/'清单.json')==研['数据版本']=='c7a6989c5f8e5cc498d77edc0cc35626641d4c7ae9bcc8d55881d22737c8eabc','资料版本不符')
    需(指纹(原片/'成片.mp4')==旧档['摘要'] and 指纹(原研/'分镜.json')==旧档['分镜摘要'],'旧片或分镜变化')
    需(研['列名']=='Sidereal Orbital Period' and 研['星球']==['金星','火星'],'引用列异常')
    for k,v in 清单.items():
        需(指纹(快照/(k+'.txt'))==v['摘要'] and v['网址']==研['网址'][k],'证据摘要不符')
    页=(快照/'行星参数.txt').read_text()
    时间表=(快照/'时间单位.txt').read_text()
    需('one complete orbit around the sun relative to fixed stars' in 页 and 'Julian year' in 时间表 and '365.25 d' in 时间表 and '86400 s' in 时间表,'主表说明缺失')
    需('noon position' in (快照/'简表说明.txt').read_text(),'太阳日定义缺失')
    def 值(中):
        r=研['取证'][中]
        row=next(t for t in re.findall(r'<tr>(.*?)</tr>',页,re.S) if '<b>'+r['行名']+'</b>' in t)
        cells=re.findall(r'<td[^>]*>(.*?)</td>',row,re.S)
        x=D(re.search(r'\d+\.\d+',cells[6])[0])
        需(x==D(r['恒星公转儒略年']) and '>B</a>' in cells[6],'表值不一致')
        return x*D('365.25')
    V,M=map(值,['金星','火星'])
    需([V,M]==list(map(D,研['精确十进制'])) and 3*V<M<4*V and round(M-3*V)==13,'取整矛盾')
    files=[原研/'研究.json',原研/'分镜.json',原片/'成片.mp4',原片/'交付.json',原片/'字幕.srt',快照/'清单.json',*sorted(快照.glob('*.txt')),*sorted(星库.glob('*.py'))]
    out={'时间':时间(),'题目':'火星过一年，金星能过几个新年？','旧任务':旧,'依据':研['网址'],'恒星公转周期儒略年':[研['取证'][k]['恒星公转儒略年'] for k in ('金星','火星')],
      '换算':'儒略年 × 365.25，单位为地球日','金星':str(V),'火星':str(M),'三个节点':[str(V*i) for i in (1,2,3)],
      '各节点火星已走比例':[str(V*i/M) for i in (1,2,3)],'比值':str(M/V),'余量天':str(M-3*V),'余量角度':str((M/V-3)*360),
      '核验文件':{str(p.relative_to(库)):[指纹(p),p.stat().st_mtime_ns,p.stat().st_size] for p in files}}
    print({k:v for k,v in out.items() if k!='核验文件'})
    存(根/'依据/周期复算.json',out)

# 每句独立置入时间轴，画面由真实声长和跨句事件共同控制。
稿=[
 ('片头','火星过一年，金星能过几个新年？'),
 ('规则','先定个规矩。看准远方一颗恒星。'),
 ('规则','行星绕太阳一圈，回到这个方向，就算过年。'),
 ('规则','我们用平均公转周期，把快慢变化摊平。'),
 ('起跑','两颗行星同时归零，共用一把时间尺。'),
 ('首圈','盯住金星。每绕完一圈，就点亮一格。'),
 ('一格','224.7个地球日，第一格亮了。'),
 ('一格','这时，火星才走了大约三分之一圈。'),
 ('二格','第二格亮起，火星快走完三分之二圈了。'),
 ('三格','第三格亮了！火星到终点了吗？'),
 ('余量','还差一点。把最后这段时间放大。'),
 ('到站','火星走完一圈，金星已经跨进第四年。'),
 ('算账','金星三圈，合起来约674.1天。'),
 ('算账','用火星一年的687天减去它，还剩约13天。'),
 ('解读','所以，3.06圈，只过了三个新年。'),
 ('辨日','这13天按地球日算。'),
 ('辨日','金星上的太阳日，要看当地两次正午的间隔。'),
 ('辨会','起点是我们选的，真实的两颗行星未必从这里出发。'),
 ('收束','这幅图能数出新年，却不能预报它们何时会合。')]
def 配音():
    d=根/'音轨'
    需((根/'依据/周期复算.json').is_file(),'请先核算')
    轴=[];首=0;段=[]
    rate=201
    for i,(章,字) in enumerate(稿,1):
        p=d/f'第{i:02}句.aiff'
        说=读数(字)
        if not p.exists():
            调用(['/usr/bin/say','-v','Tingting','-r',str(rate),'-o',p,说],18)
            存(d/f'第{i:02}句.json',dict(语速=rate,文本=说,摘要=指纹(p)))
        需(读(d/f'第{i:02}句.json')==dict(语速=rate,文本=说,摘要=指纹(p)),'音句已变，保留旧件')
        a=np.frombuffer(调用(转码+['-v','error','-i',p,'-ac','1','-ar','48000','-f','f32le','-']),'<f4')
        v=np.flatnonzero(abs(a)>.001)
        需(len(v)>800 and len(a)<48000*10 and np.isfinite(a).all(),'语音异常')
        lead=4560
        count=math.ceil((len(a)+lead)/2000)+(10 if i==len(稿) else 5)
        z=np.zeros(count*2000,np.float32)
        z[lead:lead+len(a)]=a*(.73/max(.12,float(abs(a).max())))
        段.append(z)
        轴.append(dict(序=i,场=章,字幕=字,口播=说,首帧=首,帧数=count,原声样本=len(a),头留=int(lead+v[0]),尾留=int(len(z)-lead-v[-1]-1)))
        print(i,首,count,round(首/24,2),round(count/24,2),说)
        首+=count
    print('共',首,'帧',首/24,'秒')
    需(1440<=首<=1800,'语音实际时长不在目标区间，调整稿件')
    需(not (d/'旁白.wav').exists(),'已配音')
    with wave.open(str(d/'旁白.wav'),'wb') as f:
        f.setparams((1,2,48000,0,'NONE','not compressed'))
        f.writeframes((np.concatenate(段)*32767).round().astype('<i2').tobytes())
    (d/'字幕.srt').write_text(字幕(轴),encoding='utf8')
    存(d/'时间轴.json',dict(镜头=轴,总帧=首,帧率=24,语速=rate,声线='Tingting',采样率=48000,配乐=None))
if __name__=='__main__':
    需(os.environ.get('公转隔离')=='启用','请从运行.command 启动')
    {'核算':核算,'配音':配音}[sys.argv[1]]()
