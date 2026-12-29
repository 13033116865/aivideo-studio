"""仅读取本轮浏览器联调产物。负例仅使用内存副本，无服务、无渲染。"""
from pathlib import Path
import sys,os,subprocess,json,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'程序'))
from 出样 import Engine,HOME,ROOT,read_bytes,sha,inspect,read_receipt,encode,job_id,need,now
from 证据 import MAN

def check():
    area=HOME/'隔离测试/候选草稿'
    cur=area/'浏览器实测647007'
    item='d3f3fff35a90cf6e3'
    task='任务2e9994d81936eacfbbdb4b07d68f2dc7'
    group=lambda f:json.loads(read_bytes(f/'项目状态.json'))['items'][item]
    p=group(cur)
    j=p['trial']
    need(j['state']=='ready' and j['request']['version']==2 and p['approved']==3 and not p['notes'][3])
    rec=j['receipt'];data=j['request']
    assert task==rec['任务']==job_id(data) and data['id']==item
    assert data['lines'][0]==['北半球迎来夏天，南半球正是冬天。']*2
    logs=ROOT/'改稿试制/运行记录'/task
    assert [x.name for x in logs.glob('尝试*')]==['尝试1']
    assert (HOME/'验证记录/浏览器实测647007/服务日志.txt').read_text().count('单路出样')==1
    assert read_bytes(cur/j['export'])==encode(data)
    Engine(None).verify_backend()
    b,q=inspect(rec,data,j['lock'])
    assert all(j[k]==v for k,v in q.items())
    d=(ROOT/rec['成片']).parent
    a=json.loads(read_bytes(d/'交付.json'))
    assert a['草稿']==data and a['重制镜头']==[1] and data['lines']==p['versions'][-1]['lines']
    assert a['文件'] and all(sha(read_bytes(d/name,48*1024**2))==h for name,h in a['文件'].items())
    assert not any(k for k in (a['发布'],a['自动发布'],a['外发'],a['事实已核实'],a['费用元']))
    assert a['人工评价'] is a['人工总分'] is None
    original=ROOT/MAN['专题']['四季']['成片']
    def probe(f):
        cmd=['/opt/homebrew/bin/ffprobe','-v','error','-threads','1','-show_entries',
             'stream=codec_name,codec_type,width,height,r_frame_rate,duration,nb_frames,channels,sample_rate','-of','json',str(f)]
        streams=json.loads(subprocess.check_output(cmd,timeout=18))['streams']
        v,s=streams
        assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'],s['codec_name'])==('h264',1920,1080,'24/1','aac')
        return {'路径':str(f.relative_to(ROOT)),'摘要':sha(read_bytes(f)),'视频':v,'音频':s}
    oldinfo,newinfo=map(probe,[original,d/'成片.mp4'])
    assert oldinfo['摘要']==data['binding'][2]!=newinfo['摘要']==sha(b)==rec['摘要']
    assert int(newinfo['视频']['nb_frames'])==j['frames'] and int(oldinfo['视频']['nb_frames'])==1064
    assert abs(float(newinfo['视频']['duration'])-j['frames']/24)<.00001
    assert newinfo['视频']['duration']==newinfo['音频']['duration']
    checks=[]
    def deny(name,method):
        try:method()
        except ValueError:checks.append(name);return
        raise AssertionError(name)
    deny('路径不符',lambda:read_receipt(encode(dict(rec,成片=oldinfo['路径'])),data))
    deny('任务号不符',lambda:read_receipt(encode(dict(rec,任务='任务'+'0'*32)),data))
    deny('重复回执行',lambda:read_receipt(encode(rec)+b'\n'+encode(rec),data))
    deny('额外字段',lambda:read_receipt(encode(dict(rec,额外字段=1)),data))
    deny('错误成片摘要',lambda:inspect(dict(rec,摘要='0'*64),data))
    deny('错误交付摘要',lambda:inspect(rec,data,'f'*64))
    for k,z in [('version',1),('rev',8),('approved',3),('id','e0c840c6')]:
        deny('错配 '+k,lambda:inspect(rec,dict(data,**{k:z})))
    other=copy.deepcopy(data);other['lines'][0][0]='更换了口播。'
    deny('替换口播',lambda:inspect(rec,other))
    other=copy.deepcopy(data);other['lines'][0][1]='更换了字幕。'
    deny('替换字幕',lambda:inspect(rec,other))
    return dict(核验时间=now(),任务=task,本机方案=item,脚本版=data['version'],修订号=data['rev'],首镜=data['lines'][0],
                交付文件复核数=len(a['文件']),质检项目=len(q['checks']),全部技术项通过=all(q['checks'].values()),
                原片=oldinfo,新片=newinfo,本机通过步骤=p['approved'],服务调用次数=1,回执拒收负例=checks,
                时间轴=q['timeline'],费用元=a['费用元'],发布=a['发布'],人工总分=a['人工总分'])
if __name__=='__main__':print(json.dumps(check(),ensure_ascii=False,indent=2))
