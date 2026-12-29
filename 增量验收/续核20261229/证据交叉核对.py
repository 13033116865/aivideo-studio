import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
from collections import Counter
from PIL import Image
import numpy as np
entry=read(D/'回归重计与入口实测.json')
tests=entry['本次预检']
assert len(tests)==8 and [x['退出码'] for x in tests]==[0]*5+[2]*3
assert all(x['与原结果同码同文'] is True for x in tests[:7]) and not tests[-1]['符合预期']
extra=tests[-1]; q=extra['命令'][-2]
assert q=='为什么海水是咸的？' and q in [x['主题'] for x in entry['研究历史']]
deny='只接受八大行星中两颗不同的行星，名称各写一次'
rule=path('自主选题/选题.py').read_text().splitlines()
line,=[i for i,s in enumerate(rule,1) if deny in s]
assert 'len(星) == 2' in rule[line-1] and not re.search('[水金地火木土天海]王?星',q)
assert extra['标准错误'].splitlines()==['离线核验未通过 · '+deny,'核验程序未通过，未确认交付。'] and not extra['标准输出']
summary=dict(核查时间=now(),初次断言={'命中':entry['复测符合预期数'],'总数':8,'原始文件摘要':digest(D/'回归重计与入口实测.json'),'未命中':q,'误期望':'限平均半径','实际':extra['标准错误'],'触发文件':'自主选题/选题.py','行':line,'触发语句':rule[line-1].strip(),'原因':'题面没有行星。程序先查两颗行星，再查单一指标，触发前一条件。按原输出复核，未修改原断言或程序。'},支持题退出零=5,不支持题退出二=3,与原表同题同码同文=7)
history={}
for f in sorted(T.parent.glob('实测*/逐项结果.json')):
    cases=read(f)
    history[f.parent.name]=dict(通过=sum(c['通过'] is True for c in cases),条数=len(cases),未过分组=dict(Counter(c['组'] for c in cases if not c['通过'])),摘要=digest(f))
summary['阶段记录']=history
real=sorted(P('主题制作/记录').glob('分发*.json'))
mocks=[read(f) for f in (T/'记录').glob('分发*.json')]
assert len(mocks)==21 and Counter(x['下游退出码'] for x in mocks)=={37:20,0:1} and all(x['状态']=='未确认交付' for x in mocks)
summary['测试目录记录']={'替身退出37':20,'模拟零退出缺回执':1,'已确认交付':0}
assert len(real)==3
summary['正式原件']={}
for f in real:
    rec=read(f)
    assert rec['状态']=='技术核对通过' and rec['下游退出码']==0 and digest(rec['成片'])==rec['SHA256']
    summary['正式原件'][str(f)]={'分发摘要':digest(f),'成片':rec['成片'],'SHA256':rec['SHA256'],'帧数':rec['帧数']}
assert len(set(x['SHA256'] for x in summary['正式原件'].values()))==2
summary['视频']={}
for k,v in films.items():
    video=v/'成片.mp4'; df=v/'交付.json'
    if k in ('研读','补边'):
        qcf=v/'验收/技术质检.json';info1=read(qcf);run=read(D/(k+'声画.json'));ev=read(D/(k+'来源证据.json'))
        assert run['SHA256']==ev['视频摘要']==digest(video)
        assert all(z['像素完全相同'] and not z['字区最相似镜异常帧'] for z in run['逐镜'])
        assert run['退出码']==0 and run['完整解码帧']==info1['帧数']
        media=dict(来源='本轮完整解码及存档中帧像素比对',帧数=run['完整解码帧'],样本=run['音频解码样本'],字幕项=len(run['逐镜']),完整解码日志=str((D/(k+'完整解码.log')).relative_to(root)),字幕误差毫秒=run['最大字幕边界误差毫秒'],声画差秒=info1['音画差秒'],原测响度=info1['媒体统计']['综合响度'],原测真峰=info1['媒体统计']['真峰'])
        sheet=v/'验收/分镜总览.jpg'
        with Image.open(sheet) as im:
            delta=[]
            for i,row in enumerate(run['逐镜']):
                with Image.open(row['原抽帧']) as pic:
                    src=np.asarray(pic.convert('RGB').resize((720,405),Image.Resampling.LANCZOS),dtype=np.int16)
                x=i%2*720;y=i//2*405
                crop=np.asarray(im.crop((x,y,x+720,y+405)),dtype=np.int16)
                delta.append(round(float(np.abs(src-crop).mean()),4))
        media['总览各格与直取中帧缩图平均绝对通道差']=delta
    else:
        qcf=v/'质检.json';info1=read(qcf)
        ev=read(D/'两题盲测与版本.json')['逐题'][k]
        m=ev['复用技术测量'];u=m['媒体']
        sheet=old/'抽帧20261227013543496291'/k/'顺序抽帧.jpg'
        assert m['摘要']==digest(video) and u['解码退出码']==0
        media=dict(来源='复用12月27日增量验收全解码，重核片哈希、日志、时间戳及逐镜证据',帧数=m['媒体']['帧数'],样本=ev['音轨连续样本数'],字幕项=len(info1['逐镜检查']),完整解码日志=ev['完整解码证据'],字幕误差毫秒=m['字幕最大边界误差毫秒'],声画差秒=u['声画时差秒'],原测响度=u['响度LUFS'],原测真峰=u['真峰dBTP'])
    assert all(c is True for c in info1['检查'].values()) and info1['通过'] is True
    assert media['帧数']*2000==media['样本'] and media['声画差秒']==0
    media.update(交付=str(df),质检=str(qcf),技术通过项=len(info1['检查']),秒数=round(media['帧数']/24,6),总览=str(sheet),任务或作品=v.name,成片=str(video),字节=video.stat().st_size,SHA256=digest(video),字幕=str(v/'字幕.srt'),关联文件摘要={str(g):digest(g) for g in [df,qcf,sheet,v/'字幕.srt',P(media['完整解码日志'])]})
    summary['视频'][k]=media
summary['合计']={j:sum(s[j] for s in summary['视频'].values()) for j in ['帧数','样本','字幕项','字节']}
summary['合计']['按帧时长秒']=round(summary['合计']['帧数']/24,6)
baseline=read(old/'验前.json')['版本'];start=read(D/'开工清单.json')['文件']
oldDelta={f:{'原':item,'本轮开工':start.get(f)} for f,item in baseline['文件'].items() if start.get(f)!=item}
summary['历史四字段不同记录']=oldDelta
summary['原目录中开工增项']=[k for k in start if k not in baseline['文件'] and any(k.startswith(d+'/') for d in baseline['目录'])]
summary['人审']='未进行人工视听或评分'
print(summary['合计'],summary['初次断言'],oldDelta)
print([s.get('总览各格与直取中帧缩图平均绝对通道差') for s in summary['视频'].values()])
write('四片核对数据.json',summary)
write('四片及关联原件.sha256','\n'.join(h+'  '+f for c in summary['视频'].values() for f,h in {c['成片']:c['SHA256'],**c['关联文件摘要']}.items()))
