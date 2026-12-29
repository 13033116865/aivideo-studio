"""不启动服务。独立的 WebKit 非持久窗口验证本机回听页，失败另存。"""
from pathlib import Path
from datetime import datetime
import json, hashlib, os, subprocess, sys, shutil
P=Path(__file__).resolve().parent
B=P.parent
R=B.parents[1]
mode=sys.argv[1]
out=Path(sys.argv[2]).resolve(strict=True)
temp=out/'临时'
assert out.parent==B/'实播记录' and Path(os.environ["HOME"])==temp and mode in ('分页','总页','末镜','控件')
def sha(p):
    assert p.resolve(strict=True)==p and p.is_relative_to(R) and p.is_file()
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    assert p.resolve(strict=True)==p and p.is_relative_to(R)
    return json.loads(p.read_text())
def save(p,x):
    with (out/p).open('x') as f: json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def now(): return datetime.now().astimezone().isoformat(timespec='milliseconds')
sheets=[
 ('公转','批次20261229154242419267d476标注9131b829',[3,1,5]),
 ('方图','批次20261229154431a0dbe3f14b标注722e9f5e',[7,1,5]),
 ('调用','批次20261229154441a6c1195046标注dd72914f',[3,2,4]),
 ('金星海王星','批次202612270127226d0681e487标注75f431a2',[3]),
 ('旧六片','批次2026122701252048aaa7c53b标注3533a555',[28,4])]
def load(name,key,order):
    p=B.parent/'标注记录'/key
    c=read(p/'完成.json')
    assert all(sha(p/n)==h for n,h in c['文件'].items()) and c['演练'] is False
    a=read(p/'标注.json')
    rows=[dict(start=m['镜界'][0],stop=m['镜界'][1],file=str(R/t['实测成片']),hash=t['成片摘要'],
               topic=t['专题'],num=m['镜'],kind='整镜') for t in a['条目'] for m in t['镜头']]
    assert len(rows)==c['镜数']
    return dict(name=name,legacy=True,rows=rows,order=order,page=str(p/'回听.html'))
def plans():
    if mode=='分页':return [load(*s) for s in sheets]
    ref=[r for s in sheets[:3] for r in load(*s)['rows']]
    rows=[]
    data=read(B/'逐镜定位.json')['条目']
    assert len(ref)==len(data)==21
    for r,v in zip(ref,data,strict=True):
        assert (v['专题'],v['镜'],v['镜界'])==(r['topic'],r['num'],[r['start'],r['stop']])
        rows.append(r)
        if v['短段']:
            l,h=v['短段']
            assert r['start']<=l<h<=r['stop']
            rows.append(dict(r,start=l,stop=h,kind='重点'))
    order=sorted(range(len(rows)),key=lambda i:(rows[i]['num'],rows[i]['topic']))
    if mode=='末镜':
        # 上次仅最后一镜 seeked 超限。加入同片短段作同源跳转前态，不重复其他通过项。
        order=[next(i for i,r in enumerate(rows) if (r['topic'],r['num'],r['kind'])==('方图',n,k)) for n,k in [(8,'重点'),(9,'整镜')]]
    if mode=='控件':
        order=[i for i,r in enumerate(rows) if (r['topic'],r['num'],r['kind']) in [('星球',4,'整镜'),('方图',8,'重点'),('调用',5,'重点')]]
    return [dict(name='三片',rows=rows,order=order,page=str(B/'三片回听.html'))]
report={'开始':now(),'模式':mode,'程序':{n:sha(P/n) for n in ('本机实播.command','本机实播.py','本机浏览器.m','观察播放.js')},
        '网络':'进程禁 IP 出入，页面 CSP 只加载 file: 媒体，非持久 WebKit','静音':True,'人工评分':None,
        '测试方法':'页面按钮 click，原速，记录 seeked、playing、帧数、pause 和停后两次取样。起止误差各不超过 80 ms，间隔 360 ms 后位移不超过 2 ms。',
        '页面':[],'通过':False}
observer='观察控件.js' if mode=='控件' else '观察播放.js'
if mode=='控件':
    report['程序'][observer]=sha(P/observer)
    report['测试方法']='控件交互。隐藏和恢复、暂停后 400 ms 重采样、继续、重播、播放中两次换片、最后重点段停点。'
try:
    exe=temp/'本机验证'
    args=['/Library/Developer/CommandLineTools/usr/bin/clang','-fobjc-arc','-fno-modules','-isysroot',
          '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-framework','Cocoa','-framework','WebKit',str(P/'本机浏览器.m'),'-o',str(exe)]
    subprocess.run(args,check=True,timeout=55,cwd=temp)
    for plan in plans():
        n=plan['name']
        file=Path(plan['page'])
        assert "media-src file:" in file.read_text() and "default-src 'none'" in file.read_text()
        targets={Path(r['file']):r['hash'] for r in [plan['rows'][j] for j in plan['order']]}
        assert all(sha(f)==h for f,h in targets.items())
        plan['sha']=sha(file)
        save(n+'计划.json',plan)
        item={'名称':n,'路径':str(file.relative_to(R)),'摘要':plan['sha'],'开始':now(),'计划':sha(out/(n+'计划.json'))}
        report['页面'].append(item)
        r=subprocess.run([str(exe),str(file),str(out/(n+'计划.json')),str(P/observer)],cwd=temp,capture_output=True,
                         timeout=20+11*len(plan['order']))
        item.update(退出=r.returncode,结束=now())
        try: obs=json.loads(r.stdout)
        except ValueError: obs={'失败':'未返回 JSON'}
        if r.returncode!=0: obs['诊断']=r.stderr.decode(errors='replace')[:2100]
        save(n+'观测.json',obs)
        item.update(观测=sha(out/(n+'观测.json')),通过=obs.get('通过',False),实播数=len(obs.get('结果',[])))
        print(n,item['实播数'],item['通过'],obs.get('失败',''),flush=True)
        assert item['通过'] and not r.returncode and sha(file)==plan['sha'] and (mode=='控件' or len(plan['order'])==item['实播数'])
        assert all(sha(f)==h for f,h in targets.items())
    report['通过']=True
except Exception as e:
    report['异常']=type(e).__name__+' '+str(e)[:500]
    raise
finally:
    report['结束']=now()
    save('实播.json' if report['通过'] else '失败.json',report)
    if temp.resolve()==temp and temp.is_dir(): shutil.rmtree(temp)
