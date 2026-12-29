"""独立 WebKit 测试。只读旧标注及视频，结果在启动器指定的新目录。"""
from pathlib import Path
import datetime, sys, json, hashlib, subprocess, shutil, os, fcntl
B=Path(__file__).resolve().parents[1]
H=B.parent
R=H.parent
T=H/'三片续核/程序'
cases={
 '旧六片':('批次2026122701252048aaa7c53b标注3533a555',[29,5]),
 '半径':('批次202612270127226d0681e487标注75f431a2',[4,2]),
 '公转':('批次20261229154242419267d476标注9131b829',[4,2]),
 '方图':('批次20261229154431a0dbe3f14b标注722e9f5e',[8,9]),
 '调用':('批次20261229154441a6c1195046标注dd72914f',[3,4])}
def sha(p):
    assert p.resolve(strict=True)==p and p.is_relative_to(R) and p.is_file() and p.stat().st_size<64*1024**2
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    sha(p)
    return json.loads(p.read_text())
def now():return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')
def plan(name,source):
    key,order=cases[name]
    d=H/'标注记录'/key
    receipt=read(d/'完成.json')
    assert not receipt['演练'] and all(sha(d/n)==h for n,h in receipt['文件'].items())
    a=read(d/'标注.json')
    assert a['源封存摘要']==sha(H/'实测记录'/a['源批次']/'封存.json')
    rows=[]
    for item in a['条目']:
        f=R/item['实测成片']
        assert sha(f)==item['成片摘要']
        if item['演练日期']:
            auth=item['演练日期']
            assert auth['生效日']<=now()[:10]<=auth['截止日']
        for m in item['镜头']:
            rows.append(dict(file=str(f),hash=item['成片摘要'],start=m['镜界'][0],stop=m['镜界'][1],
                             topic=item['专题'],num=m['镜'],kind='整镜'))
    assert len(rows)==receipt['镜数']
    page=(d/'回听.html') if source else (B/'独立页'/(name+'.html'))
    if not source:
        record=read(B/'页面清单.json')[name]
        assert sha(page)==record['修订'] and sha(d/'回听.html')==record['封存原页']
    assert "media-src file:" in page.read_text() and "default-src 'none'" in page.read_text()
    return dict(name=name,rows=rows,page=str(page),sha=sha(page),legacy=source,order=[i-1 for i in order])

def main():
    mode=sys.argv[1]
    out=Path(sys.argv[2]).resolve(strict=True)
    temp=out/'临时'
    assert out.parent==B/'实播记录' and Path(os.environ['HOME'])==temp and temp.resolve(strict=True)==temp
    def save(n,v):
        with (out/n).open('x') as f:json.dump(v,f,ensure_ascii=False,indent=2)
    lock=(H/'运行缓存/单路锁').open('rb')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    host=B/'程序/前台验证.m'
    js=T/'观察播放.js'
    assert sha(host)=='f4d7a89b3c0659cbcacbcc10974674cf5d1e0bebe23c465433593ef429dfab9b'
    assert sha(js)=='92f1e511e73b91a41c66e26861ca9e32cc435c0ecd0d109569af44bd348c74ea'
    result={'开始':now(),'模式':mode,'通过':False,'测试条件':'禁 IP 出入，非持久 WebKit，静音原速。仅原页允许 850 ms 后补按原生播放。起止偏差限 80 ms，至少 3 帧，360 ms 复测漂移不超过 2 ms。',
            '程序':{p.name:sha(p) for p in [host,js,Path(__file__).resolve(),B/'程序/前台.command']},'页面':[],'人工评分':None}
    try:
        exe=temp/'隔离实播'
        subprocess.run(['/Library/Developer/CommandLineTools/usr/bin/clang','-fobjc-arc','-fno-modules','-isysroot',
             '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-framework','Cocoa','-framework','WebKit',str(host),'-o',str(exe)],
             check=True,timeout=50,cwd=temp)
        for name in cases:
            if name not in ('旧六片','调用'):continue
            a=plan(name,mode=='原页')
            if name=='旧六片':a['order']=[10,18,38,45]
            save(name+'计划.json',a)
            r=subprocess.run([str(exe),a['page'],str(out/(name+'计划.json')),str(js)],capture_output=True,cwd=temp,timeout=65)
            try: obs=json.loads(r.stdout)
            except ValueError: obs={'失败':'无浏览器回执','诊断':r.stderr.decode(errors='replace')[:350]}
            save(name+'观测.json',obs)
            rows=obs.get('结果',[])
            ok=(r.returncode==0 and obs.get('通过') and obs.get('网页外链资源数')==0 and len(rows)==len(a['order'])
               and all(z['通过'] and (a['legacy'] or z['额外动作'] is None) for z in rows) and plan(name,mode=='原页')['sha']==a['sha'])
            item={'名称':name,'页面摘要':a['sha'],'计划摘要':sha(out/(name+'计划.json')),'观测摘要':sha(out/(name+'观测.json')),
                  '通过':bool(ok),'段数':len(rows),'补按数':sum(bool(z['额外动作']) for z in rows),'失败':obs.get('失败')}
            result['页面'].append(item)
            print(name,ok,item['段数'],item['补按数'],item['失败'],flush=True)
        result['通过']=bool(result['页面']) and all(i['通过'] for i in result['页面'])
    finally:
        result['结束']=now()
        save('结果.json',result)
        if temp.resolve()==temp and temp.is_dir():shutil.rmtree(temp)
    sys.exit(0 if result['通过'] else 2)
if __name__=='__main__':main()
