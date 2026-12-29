"""核对本次补验和原证据。新建记录只允许执行一次，默认只读。"""
from pathlib import Path
import sys, json, subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 补验 import B,H,T,R,read,sha,plan,cases
def cmd(*args):
    k=subprocess.run(args,cwd=R,capture_output=True,text=True,timeout=55)
    if k.returncode: raise ValueError(k.stdout+k.stderr)
    return k.stdout
def check_runs(folder):
    d=B/'实播记录'/folder
    receipt=read(d/'结果.json')
    assert receipt['人工评分'] is None and receipt['通过']==(folder not in ['修订b2WwRy','跨片tiUiGf','前台eGGkP5'])
    for f,h in receipt['程序'].items():
        assert sha((T if f in ('本机浏览器.m','观察播放.js') else B/'程序')/f)==h
    mode=receipt['模式']
    rows=[]
    for p in receipt['页面']:
        name=p['名称']
        a=d/(name+'计划.json')
        b=d/(name+'观测.json')
        assert sha(a)==p['计划摘要'] and sha(b)==p['观测摘要']
        x,y=read(a),read(b)
        ex=plan(name,mode=='原页')
        if mode in ('跨片','前台') and name=='旧六片':ex['order']=[10,18,38,45]
        assert x==ex and y['链接和时码一致'] and y['通过']==p['通过']
        if not p['通过']:
            assert (folder,name) in [('修订b2WwRy','调用'),('跨片tiUiGf','旧六片'),('前台eGGkP5','调用')]
            z=y['结果'][-1]
            assert not z['通过'] and z['可见']=='hidden' and y['失败']=='镜尾停止偏差'
            assert z['暂停事件毫秒']<z['期望毫秒'][1]-80
            assert any(e['事件']=='pause' and [e['时钟'],'hidden'] in y['可见性'] for e in z['事件'])
            continue
        assert y['网页外链资源数']==0
        assert p['通过'] and p['页面摘要']==x['sha'] and 'AppleWebKit' in y['引擎']
        for i,z in zip(x['order'],y['结果'],strict=True):
            t=x['rows'][i]
            assert z['按钮']==i+1 and z['通过'] and z['视频尺寸']==[1920,1080]
            assert (t['topic'],t['num'])==(z['专题'],z['镜'])
            l,h=z['期望毫秒']
            assert [l,h]==[t['start'],t['stop']]
            assert z['可见']=='visible' and (mode=='原页' or z['额外动作'] is None)
            assert {'playing','pause','seeked'}<={v['事件'] for v in z['事件']}
            assert l<z['播放中']<h and z['视频帧回调数']>=3
            err=[abs(z[key]-ref) for key,ref in [('定位毫秒',l),('播放首时',l),('暂停事件毫秒',h),('停止毫秒',h)]]
            assert max(err)<=80 and z['再次取样'][0] and abs(z['再次取样'][1]-z['停止毫秒'])<=2
            rows.append({'页面':name,'专题':z['专题'],'镜':z['镜'],'补按':bool(z['额外动作']),'目标':[l,h],
                         '定位':z['定位毫秒'],'播放首时':z['播放首时'],'停止':z['停止毫秒'],'帧回调':z['视频帧回调数'],
                         '自然结束':z['自然结束'],'复采位置':z['再次取样'][1],'原片':t['file'],'事件文件':str(b.relative_to(R))})
    return {'目录':folder,'结果摘要':sha(d/'结果.json'),'全轮通过':receipt['通过'],'失败页面':[p['名称'] for p in receipt['页面'] if not p['通过']],'通过段数':len(rows),'补按次数':sum(i['补按'] for i in rows),'结果':rows}
def main():
    assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
    cmd(sys.executable,'-IB',str(B/'程序/生成.py'),'核对')
    cmd(sys.executable,'-IB',str(T/'交付核查.py'))
    runs=[check_runs(n) for n in folders]
    first,partial,skipped,extra,pyyaml=[s['结果'] for s in runs]
    assert len(partial)==8 and not skipped and len(extra)==4 and len(pyyaml)==2
    second=partial+pyyaml
    third=[z for z in extra if z['页面']=='旧六片']
    assert [(x['页面'],x['目标'],x['原片']) for x in first]==[(x['页面'],x['目标'],x['原片']) for x in second]
    assert len(first)==len(second)==10 and len(third)==4
    fixed=second+third
    assert len(set(x['原片'] for x in fixed))==10 and not any(x['补按'] for x in fixed)
    verification=[]
    for name,(key,_) in cases.items():
        n=key.split('标注')[0]
        entry=(T/'开源片.command') if name in ('方图','调用') else (H/'运行.command')
        a=json.loads(cmd('/bin/zsh','-f',str(entry),'核查',n))
        assert a['重新解码及比对'] and not a['重新推理'] and a['批次']==n
        d=H/'实测记录'/n
        for item in read(d/'汇总.json')['条目']:
            p=d/item['专题']
            raw=read(p/'原转写.json')
            meta=read(p/'解码.json')
            assert raw['音频摘要']==meta['音频摘要']==item['音频摘要']
            assert item['人工总分'] is item['人工评价'] is None
            words=[(s['id'],j,u['word'],round(1000*u['start']),round(1000*u['end'])) for s in raw['原转写']['segments'] for j,u in enumerate(s['words'])]
            shots=read(p/'逐镜.json')['镜头']
            assert words==[(u['段'],u['词'],u['原文'],u['起'],u['止']) for s in shots for u in s['词证据']]
            assert ''.join(s['识别'] for s in shots)==raw['原转写']['text']
            assert all(s['字幕减镜界毫秒']==[0,0] and s['设计字幕']==s['实际字幕']['字'] for s in shots)
            verification.append({'批次':n,'页面':name,'专题':item['专题'],'封存':sha(d/'封存.json'),'成片':item['实测成片'],
                      '原片摘要':item['成片摘要'],'原转写摘要':sha(p/'原转写.json'),'镜数':len(shots),'词条':len(words),
                      '整轨秒':meta['解码秒'],'单镜复听':item['复听镜'],'只读核查':a})
    assert len(verification)==10 and sum(v['镜数'] for v in verification)==77
    assert sum(v['词条'] for v in verification[-3:])==364
    stats={'修订页实播数':len(fixed),'涉及原片':len(set(v['原片'] for v in fixed)),
        '定位最大误差毫秒':max(abs(z['目标'][0]-z['定位']) for z in fixed),
        '播放首时最大误差毫秒':max(abs(z['目标'][0]-z['播放首时']) for z in fixed),
        '停止最大误差毫秒':max(abs(z['目标'][1]-z['停止']) for z in fixed),
        '停后最大位移毫秒':max(abs(z['停止']-z['复采位置']) for z in fixed),
        '原页补按数':runs[0]['补按次数'],'修订页补按数':sum(z['补按'] for z in fixed)}
    obj={'实播统计':stats,'实播详情':runs,'音轨复核':verification,'旧证据保留':True,'新增推理':False,'人工评分':None,'自动发布':False}
    out=B/'核查记录.json'
    if sys.argv[1:]==['记录']:
        with out.open('x') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
    else:assert not sys.argv[1:] and read(out)==obj
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=='__main__':
    folders=['原页AnrI7F','修订b2WwRy','跨片tiUiGf','前台eGGkP5','调用xKpVsl']
    main()
