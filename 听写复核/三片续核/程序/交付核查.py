"""基于封存、真实浏览器事件和三片定版比较，只读取证，不重放、不推理。"""
from pathlib import Path
import json,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 定位汇编 import base, root, collect, read, digest, checks, render

def readrun(folder,ok):
    d=base/'实播记录'/folder
    r=read(d/('实播.json' if ok else '失败.json'))
    assert r['通过'] is ok and r['静音'] and r['人工评分'] is None
    evidence=[]
    for item in r['页面']:
        n=item['名称']
        pp=d/(n+'计划.json')
        obs=d/(n+'观测.json')
        assert digest(pp)==item['计划'] and digest(obs)==item['观测']
        a=read(pp)
        assert item['摘要']==digest(root/item['路径'])==a['sha'] and a['page']==str(root/item['路径'])
        o=read(obs)
        assert o['通过'] is ok
        if r['模式']!='控件':
            assert o['链接和时码一致'] and o['按钮数']==len(a['rows'])
            assert len(o['结果'])==len(a['order'])==item['实播数']
            assert (not ok or o['网页外链资源数']==0)
            for z,i in zip(o['结果'],a['order'],strict=True):
                t=a['rows'][i]
                assert i+1==z['按钮'] and (t['topic'],t['num'],t['kind'])==(z['专题'],z['镜'],z['范围'])
                l,h=z['期望毫秒']
                assert [t['start'],t['stop']]==[l,h] and z['视频尺寸']==[1920,1080]
                if r['模式']!='分页':
                    assert z['额外动作'] is None and z['可见']=='visible'
                if not z['通过']:continue
                ev={v['事件'] for v in z['事件']}
                assert {'playing','pause'}<=ev and (l==0 or 'seeked' in ev)
                assert abs(z['播放首时']-l)<=80 and (l==0 or abs(z['定位毫秒']-l)<=80)
                assert l<z['播放中']<h and max(z['帧增量'],z['视频帧回调数'])>=3
                assert abs(z['停止毫秒']-h)<=80 and abs(z['暂停事件毫秒']-h)<=80
                assert z['再次取样'][0] and abs(z['再次取样'][1]-z['停止毫秒'])<=2
        evidence.append(o)
    return evidence

def main():
    data=collect()
    assert data==read(base/'逐镜定位.json') and render(data)==(base/'三片回听.html').read_text()
    manifest=read(root/'本轮看片/定版清单.json')
    asr=[]
    for k,b in zip(('公转周期','开源解说','数据解析'),data['批次'],strict=True):
        m=manifest[k]
        orig=(root/b['原件']).parent
        assert m['成片摘要']==b['成片摘要'] and m['编号']==b['任务'] and m['交付摘要']==digest(orig/'交付.json')
        checks(orig,m.get('证据',{}))
        d=base.parent/'实测记录'/b['批号']
        e=read(d/'引擎.json')
        q=read(d/'汇总.json')
        u,=q['条目']
        assert not e['允许下载'] and e['仅音频输入'] and e['参数']['initial_prompt'] is None and e['参数']['condition_on_previous_text'] is False
        assert e['版本']['mlx-whisper']=='0.4.3' and e['文件']['weights.npz']=='55b6674c9b339702d486e2b1573839a66f8ec8f821ed2886993ef717a86b09f5'
        assert not any(q[n] for n in ('演练','自动发布','外发','写入知识库','改动原件'))
        assert u['人工评价'] is None and u['人工总分'] is None and q['调用数']==1+len(u['复听镜'])==4
        assert len(read(d/u['专题']/'逐镜.json')['镜头'])==b['镜数']
        asr.append({'片名':b['片名'],'封存摘要':b['封存摘要'],'定版一致':True,'镜数':b['镜数'],'单镜复听':u['复听镜'],'差异镜':u['差异镜']})
    old=readrun('分页J70sN2',True)
    legacy=[z for o in old for z in o['结果']]
    assert len(legacy)==12 and all(z['通过'] for z in legacy)
    mainrun,=readrun('总页P70jot',False)
    retry,=readrun('末镜ylTMXx',True)
    controls,=readrun('控件BSfhjD',True)
    assert controls['隐藏对照'] and controls['恢复对照'] and abs(controls['停点']-21150)<=80
    assert controls['手动暂停'][0]==controls['手动暂停'][1]<controls['恢复位置'] and abs(controls['重播位置']-13417)<=80
    prev=mainrun['结果']
    assert len(prev)==30 and all(v['通过'] for v in prev[:-1]) and not prev[-1]['通过']
    assert prev[-1]['专题']=='方图' and prev[-1]['镜']==9 and prev[-1]['定位毫秒']==45716
    assert [x['按钮'] for x in retry['结果']]==[x['按钮'] for x in prev[-2:]]
    assert all(v['通过'] for v in retry['结果'])
    rows=prev[:-1]+retry['结果'][-1:]
    assert sorted(v['按钮'] for v in rows)==list(range(1,31))
    assert sum(v['范围']=='整镜' for v in rows)==21
    assert sum(v['范围']=='重点' for v in rows)==9
    x={'当前总页摘要':digest(base/'三片回听.html'),'逐镜定位摘要':digest(base/'逐镜定位.json'),
       '机器复核':asr,'旧模板抽测':{'段数':len(legacy),'需额外原生播放':sum(bool(z['额外动作']) for z in legacy)},
       '前台整轮':{'通过数':29,'总数':30,'未过':'方图第9镜定位完成事件延迟','记录':'总页P70jot/失败.json'},
       '定向补测':{'定位':retry['结果'][-1]['定位毫秒'],'停止':retry['结果'][-1]['停止毫秒'],'记录':'末镜ylTMXx/实播.json'},
       '累计逐按钮通过数':len(rows),'控件实测':controls['通过'],'人工评分':None,
       '原速实播明细':[{'专题':z['专题'],'镜':z['镜'],'范围':z['范围'],'期望':z['期望毫秒'],'定位':z['定位毫秒'],'暂停':z['暂停事件毫秒'],
          '帧回调':z['视频帧回调数'],'停后重采样':z['再次取样'],'来源':'末镜ylTMXx' if i==29 else '总页P70jot'} for i,z in enumerate(rows)],
       '通过样本最大误差毫秒':{key:max(abs(z[key]-z['期望毫秒'][i]) for z in rows) for key,i in [('定位毫秒',0),('播放首时',0),('暂停事件毫秒',1),('停止毫秒',1)]},
       '自然结束数':sum(v['自然结束'] for v in rows),'最大停后位移毫秒':max(abs(z['再次取样'][1]-z['停止毫秒']) for z in rows)}
    if sys.argv[1:]==['记录']:
        with (base/'交付核查.json').open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2)
    else:
        assert not sys.argv[1:] and read(base/'交付核查.json')==x
    print(json.dumps({k:v for k,v in x.items() if k!='原速实播明细'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
