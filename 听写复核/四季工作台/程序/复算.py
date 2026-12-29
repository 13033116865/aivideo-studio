"""复算工作台成片证据，生成独立回听页。默认只读，绝不重新推理。"""
import json,sys,subprocess,hashlib,re
from pathlib import Path
from html import escape
P=Path(__file__).resolve().parent
B=P.parent
H=B.parent
R=H.parent
T=H/'三片续核/程序'
sys.path.insert(0,str(T))
from 定位汇编 import render,digest,read,checks
任务='任务2e9994d81936eacfbbdb4b07d68f2dc7'
批='批次202612291614126e18411186'
D=H/'实测记录'/批
A=H/'标注记录'/(批+'标注60e514fc')
旧=H/'实测记录/批次2026122701252048aaa7c53b'
片=R/'改稿试制/试制任务'/任务/'成片.mp4'
定位=[
 ('优先听','新开场。整轨为“北半球”，单镜为“被半球”。两轮都有“迎来夏天”，都把 2.580–2.980 秒的“正是”写成同音的“正式”。请核对开头的“北”和两句之间的停顿。'),
 ('月份','3.960–4.260 秒是一月。“却 / 确”同音。'),
 ('优先听','8.300–8.620 秒两轮都把“地轴”写成“地肘”。留意 zhóu 和 zhǒu 的声调。10.680–11.820 秒两轮数值均为 23.4 度。'),
 ('术语','12.920–13.240 秒又出现“地肘”。14.940–15.240 秒是六月。'),
 ('角度','18.460–19.100 秒为 40 度。“纬 / 尾”同音，19.820–20.120 秒的“正午”写作“政务”，留意末字声调。'),
 ('优先听','首字“同”的模型时间横跨镜界。SRT 从 21.500 秒开始，波形在 21.630 秒出现有效声。请听“一束光”“照得越斜”“摊得越开”的连读。'),
 ('优先听','26.780–28.160 秒为北边 14.8 小时，29.020–30.200 秒为南边 9.2 小时。两轮数字与方向一致，“昼 / 皱 / 咒”同音。'),
 ('月份','30.880–31.600 秒为十二月。按数字、标点处理后与参考相同。'),
 ('术语','37.160–37.520 秒“赤道”写作“斥道”，37.880–38.200 秒“昼夜”写作“皱叶”，均可同音。'),
 ('收尾','40.620–41.040 秒“白昼”写作“白皱”。末镜终点 44.250 秒。')]
def 核算():
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    h=json.loads(subprocess.check_output(['/bin/zsh','-f',str(P/'新稿.command'),'核查',批],timeout=45))
    assert h['重新解码及比对'] and not h['重新推理'] and h['人工总分'] is None and not h['演练']
    seal=read(D/'封存.json')
    checks(D,seal['文件'])
    checks(A,read(A/'完成.json')['文件'])
    a=read(A/'标注.json')
    assert a['源封存摘要']==digest(D/'封存.json')
    p=D/'改稿'
    z=read(p/'逐镜.json')
    raw=read(p/'原转写.json')
    q=read(D/'汇总.json')
    e=read(D/'引擎.json')
    assert e['仅音频输入'] and not e['允许下载'] and e['单路'] and e['参数']['initial_prompt'] is None and not e['参数']['condition_on_previous_text']
    assert q['调用数']==4 and z['复听镜']==[1,3,7] and z['任务']==任务 and digest(片)==z['成片摘要']
    assert raw['样本数']==708000 and raw['音频摘要']==z['音频摘要']
    seq=[(s['id'],i,w['word'],round(w['start']*1000),round(w['end']*1000)) for s in raw['原转写']['segments'] for i,w in enumerate(s['words'])]
    shots=z['镜头']
    assert seq==[(w['段'],w['词'],w['原文'],w['起'],w['止']) for m in shots for w in m['词证据']]
    assert ''.join(m['识别'] for m in shots)==raw['原转写']['text']
    oldfile=旧/'四季/逐镜.json'
    assert digest(oldfile)==read(旧/'封存.json')['文件']['四季/逐镜.json']
    old=read(oldfile)
    draft=read(片.parent/'草稿.json')
    assert draft['binding'][:3:2]==[old['任务'],old['成片摘要']] and old['音频摘要']!=z['音频摘要']
    delta=[m['镜'] for m,v in zip(shots,old['镜头'],strict=True) if (m['口播'],m['设计字幕'])!=(v['口播'],v['设计字幕'])]
    assert delta==[1] and len(shots)==10
    assert all('迎来夏天' in s and '正式冬天' in s and '却在过冬' not in s for s in (shots[0]['识别'],shots[0]['复听']['原文']))
    expected={2:['1月'],3:['23.4度'],4:['6月'],5:['40度'],7:['14.8小时','9.2小时'],8:['12月']}
    def values(s):return re.findall(r'\d+(?:\.\d+)?(?:度|月|小时)',s)
    info={'任务':任务,'批次':批,'核查':h,'成片':z['实测成片'],'成片摘要':digest(片),'原转写摘要':digest(p/'原转写.json'),
       '封存摘要':digest(D/'封存.json'),'标注摘要':digest(A/'标注.json'),'旧稿记录摘要':digest(oldfile),'旧稿首句':old['镜头'][0]['口播'],
       '变更镜':delta,'新稿版本':draft['version'],'修订':draft['rev'],'调用数':q['调用数'],'单镜复听':z['复听镜'],
       '词条数':len(seq),'音频样本数':raw['样本数'],'镜数':10,'时间单位':'成片绝对毫秒。字幕差值为 SRT 减对应边界。','条目':[]}
    axis=read(片.parent/'时间轴.json')
    for m,u,v,g,slot,tip in zip(shots,a['条目'][0]['镜头'],old['镜头'],draft['lines'],axis['镜头'],定位,strict=True):
        i=m['镜']
        text=u['原文']
        assert [m['口播'],m['实际字幕']['字']]==g==[text['口播参考'],text['外置字幕']]
        assert text['整片']==m['识别'] and m['设计字幕']==g[1]
        lo=slot['首帧'];hi=lo+slot['帧数']
        assert [m['起'],m['止']]==u['镜界']==u['字幕起止']==[round(f*1000/24) for f in (lo,hi)]
        assert m['字幕减镜界毫秒']==[0,0] and m['波形']['有效毫秒']>=80 and m['字幕减声界毫秒'][0]<=0<=m['字幕减声界毫秒'][1]
        shift=[m[k]-v[k] for k in ('起','止')]
        assert shift[0] in ([-84,-83] if i>1 else [0]) and shift[1] in [-84,-83]
        nums={k:values(m['规范'][k]['结果']) for k in ('参考','识别','实际字幕')}
        if m['复听']:
            assert text['单镜']==m['复听']['原文']==read(p/f'单镜复听{i}.json')['原转写']['text']
            nums['单镜']=values(m['复听']['规范']['结果'])
        assert all(x==expected.get(i,[]) for x in nums.values()),(i,nums)
        info['条目'].append({'片名':'四季','镜':i,'镜界':u['镜界'],'帧区间左闭右开':[lo,hi],'新减旧镜界毫秒':shift,'短段':None,
          '原件':z['实测成片'],'原文':text,'标签':tip[0],'复核提示':tip[1],'数字与单位':nums,'初筛':m['疑点'],'初筛说明':m['说明'],
          '波形毫秒':[m['波形']['起'],m['波形']['止']],**{k:m[k] for k in ['字幕减镜界毫秒','字幕减词界毫秒','字幕减声界毫秒']}})
    return info
def 网页(info):
    return (render(info).replace('三片回听','四季 · 新稿回听').replace('21 镜','10 镜').replace('四季 <span>','四季 <span>')
        .replace('四季 01','新开场').replace('四季 03','地轴与倾角').replace('四季 06','连读').replace('四季 07','白昼时长')
        .replace('整镜按镜头边界停止，重点段保留前后语境。','第 2 版 · 修订 9。请留在前台，按镜头边界停止。')
        .replace('<h2>四季<span>','<h2>工作台新稿<span>')
        .replace('这里不记录操作、不评分。','这里不记录操作、不评分。<br><a href="核验说明.md">核验说明</a>　<a href="逐镜定位.json">逐镜记录</a>'))
if __name__=='__main__':
    info=核算()
    out={'逐镜定位.json':json.dumps(info,ensure_ascii=False,indent=2)+'\n','十镜回听.html':网页(info)}
    for name,body in out.items():
        if sys.argv[1:]==['新建']:
            with (B/name).open('x') as f:f.write(body)
        else:
            assert not sys.argv[1:] and (B/name).read_text()==body
    print(json.dumps({'批次':批,'变更镜':info['变更镜'],'镜数':len(info['条目']),'词条':info['词条数'],
        '数值与单位':sum(len(m['数字与单位']['参考']) for m in info['条目']),'时码一致':True,'重新推理':False},ensure_ascii=False))
