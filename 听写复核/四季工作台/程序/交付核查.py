"""校验新稿全部实播样本与重复阻断，默认只读。"""
import sys,subprocess,json,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 复算 import B,H,T,P,批,片,任务,digest,read
def main():
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    data=json.loads(subprocess.check_output([sys.executable,'-IB',str(P/'复算.py')],timeout=60))
    rec=B/'实播记录/听测全部NcV5Ko'
    r=read(rec/'结果.json')
    o=read(rec/'观测.json')
    p=read(rec/'计划.json')
    x=read(B/'逐镜定位.json')
    for f in [H/'回听补验/程序/前台验证.m',T/'观察播放.js',B/'十镜回听.html',P/'实播.py',P/'实播.command',B/'逐镜定位.json']:
        assert r['摘要'][f.name]==digest(f)
    assert r['观测摘要']==digest(rec/'观测.json') and r['计划摘要']==digest(rec/'计划.json')
    assert r['通过'] and r['退出码']==0 and o['通过'] and o['链接和时码一致'] and o['网页外链资源数']==0
    assert sorted(p['order'])==list(range(10)) and o['按钮数']==10 and p['sha']==digest(B/'十镜回听.html')
    assert r['人工评分'] is None and r['通过段']==[j+1 for j in p['order']]
    checks=[]
    for j,z in zip(p['order'],o['结果'],strict=True):
        m=p['rows'][j]
        assert m['file']==str(片) and m['hash']==x['成片摘要'] and z['镜']==z['按钮']==j+1
        l,h=z['期望毫秒']
        assert [l,h]==x['条目'][j]['镜界']==[m['start'],m['stop']]
        assert z['通过'] and z['可见']=='visible' and z['额外动作'] is None and z['视频帧回调数']>=3
        assert l<z['播放中']<h and {'seeked','playing','pause'}<={v['事件'] for v in z['事件']}
        err=[abs(z[k]-u) for k,u in [('定位毫秒',l),('播放首时',l),('暂停事件毫秒',h),('停止毫秒',h)]]
        drift=abs(z['再次取样'][1]-z['停止毫秒'])
        assert max(err)<=80 and z['再次取样'][0] and drift<=2
        checks.append({'镜':j+1,'目标':[l,h],'定位':z['定位毫秒'],'停止':z['停止毫秒'],'误差毫秒':err,'复采位移毫秒':drift})
    tests=[]
    for op,ident,want in [('预检',任务,'已有转写'),('核查','批次2026122701252048aaa7c53b','不是本次工作台批次')]:
        t=subprocess.run(['/bin/zsh','-f',str(P/'新稿.command'),op,ident],capture_output=True,text=True,timeout=45)
        assert t.returncode==2 and want in json.loads(t.stdout)['阻断']
        tests.append({'操作':op,'对象':ident,'退出码':t.returncode,'返回':json.loads(t.stdout)})
    data.update(实播核查=checks,实播通过镜数=len(checks),阻断=tests,原片摘要=digest(片),人工总分=None,自动发布=False)
    out=B/'交付核查.json'
    if sys.argv[1:]==['记录']:
        with out.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2)
    else:assert not sys.argv[1:] and read(out)==data
    for url in re.findall(r'\]\(([^)]*)\)',(B/'核验说明.md').read_text()):
        name,_,anchor=url.partition('#')
        assert (B/name).is_file(),name
        if anchor:assert 'id="'+anchor+'"' in (B/name).read_text()
    print(json.dumps({k:v for k,v in data.items() if k not in ['实播核查','阻断']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
