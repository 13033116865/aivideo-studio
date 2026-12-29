from pathlib import Path
import sys,json,os,fcntl,subprocess,shutil,datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 复算 import P,B,H,T,片,核算,网页,read,digest
def now():return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')
def main():
    mode=sys.argv[1]
    o=Path(sys.argv[2]).resolve(strict=True)
    temp=o/'临时'
    assert o.parent==B/'实播记录' and temp.resolve(strict=True)==temp and Path(os.environ['HOME'])==temp
    def save(n,x):
        with (o/n).open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2)
    host=H/'回听补验/程序/前台验证.m'
    obs=T/'观察播放.js'
    page=B/'十镜回听.html'
    assert digest(host)=='f4d7a89b3c0659cbcacbcc10974674cf5d1e0bebe23c465433593ef429dfab9b'
    assert digest(obs)=='92f1e511e73b91a41c66e26861ca9e32cc435c0ecd0d109569af44bd348c74ea'
    report={'开始':now(),'模式':mode,'通过':False,'人工评分':None,'条件':'WebKit 非持久视图，禁 IP 出入，静音原速，无额外播放动作。定位及停止各限 80 毫秒，停后 360 毫秒复采位移限 2 毫秒。',
        '摘要':{f.name:digest(f) for f in (host,obs,page,P/'实播.py',P/'实播.command',B/'逐镜定位.json')}}
    try:
        # 入口核查由外部逐项执行；本沙盒内只读已校验的聚合，不嵌套 sandbox-exec。
        info=read(B/'逐镜定位.json')
        assert page.read_text()==网页(info) and digest(片)==info['成片摘要'] and len(info['条目'])==10
        lock=(H/'运行缓存/单路锁').open('rb')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        rows=[dict(file=str(片),hash=info['成片摘要'],start=m['镜界'][0],stop=m['镜界'][1],topic='四季',num=m['镜'],kind='整镜') for m in info['条目']]
        order=[0,2,6,5,1,3,4,7,8,9] if mode=='全部' else [int(mode)-1]
        plan=dict(name='四季工作台',page=str(page),sha=digest(page),rows=rows,order=order,legacy=False)
        save('计划.json',plan)
        exe=temp/'实播验证'
        subprocess.run(['/Library/Developer/CommandLineTools/usr/bin/clang','-fobjc-arc','-fno-modules','-isysroot',
          '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-framework','Cocoa','-framework','WebKit',str(host),'-o',str(exe)],check=True,cwd=temp,timeout=45)
        r=subprocess.run([str(exe),str(page),str(o/'计划.json'),str(obs)],cwd=temp,capture_output=True,timeout=120)
        y=json.loads(r.stdout)
        save('观测.json',y)
        report.update(退出码=r.returncode,观测摘要=digest(o/'观测.json'),计划摘要=digest(o/'计划.json'),通过段=[z['镜'] for z in y['结果'] if z['通过']],失败=y.get('失败'))
        report['通过']=not r.returncode and y['通过'] and y['网页外链资源数']==0 and y['链接和时码一致'] and len(y['结果'])==len(order) and all(z['额外动作'] is None and z['可见']=='visible' and z['通过'] for z in y['结果']) and digest(片)==info['成片摘要'] and digest(page)==plan['sha']
    finally:
        report['结束']=now()
        save('结果.json',report)
        if temp.is_dir() and temp.resolve()==temp:shutil.rmtree(temp)
        print(json.dumps(report,ensure_ascii=False))
    sys.exit(0 if report['通过'] else 2)
if __name__=='__main__':main()
