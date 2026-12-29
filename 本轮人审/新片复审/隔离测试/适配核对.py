import sys,subprocess,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'程序'))
from 收录 import *
def reject(fn):
    try:fn()
    except (ValueError,KeyError,TypeError):return
    raise AssertionError('未能拒绝无效数据')
def run():
    spec,st=previous()
    result=[]
    for path,planet in [(A,False),(B/'音轨',True)]:
        shots,n=timeline(path/'时间轴.json',path/'字幕.srt',planet)
        for a,b in zip(shots,shots[1:]):need(a['end']==b['start'],'时码不连续')
        k='总帧' if planet else '帧数'
        # 只在内存中测试拒绝错误报告，不生成冒充成片的媒体或真实评分。
        q={'通过':False,'成片摘要':'测试',k:n,'检查':{str(j):True for j in range(22)}}
        reject(lambda:checks(q,'测试',n,planet))
        q['通过']=True
        reject(lambda:checks(q,'错片',n,planet))
        reject(lambda:checks(q,'测试',n+1,planet))
        q['检查']['0']=False
        reject(lambda:checks(q,'测试',n,planet))
        result.append(dict(时间轴=link(path/'时间轴.json'),帧=n,镜数=len(shots),首毫秒=shots[0]['start'],尾毫秒=shots[-1]['end'],拦截异常报告=4))
    stub=dict(id='模拟甲',name='演练',title='虚拟数据',domain='隔离演练',sha='甲',delivery='乙',hashes=dict(qc='丙',sub='丁',timeline='戊'),qc=1,ms=2000,shots=[dict(n=1,start=0,end=1000),dict(n=2,start=1000,end=2000)],asr='无')
    _,page=build([stub],[])
    src=page.split('<script>')[1].split('</script>')[0]
    subprocess.run(['node','--check'],input=src,text=True,check=True)
    demo=src.split('const $=')[0]+"""
const r=reviewRules(data.spec),f=data.films[0],assert=require('node:assert/strict');
const d=r.fresh();
assert.equal(r.evaluate(f,d,{}).总分,null);
d.短评.push(r.entry(f,4,1000,'虚拟定位测试'));
const raw=r.save(f,d,{});
assert.equal(r.restore(f,raw).短评[0].镜,2);
assert.throws(()=>r.restore({...f,id:'模拟乙'},raw));
assert.throws(()=>r.restore({...f,sha:'错片'},raw));
assert.throws(()=>r.restore({...f,hashes:{...f.hashes,timeline:'错时轴'}},raw));
"""
    subprocess.run(['node'],input=demo,text=True,check=True)
    print(plain(dict(实测时刻=datetime.now().astimezone().isoformat(),输入时码核对=result,隔离模拟草稿='空表、时码短评回读、跨任务、错指纹、错时轴拦截通过',真人分数=None)))
if __name__=='__main__':run()
