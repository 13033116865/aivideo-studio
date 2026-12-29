"""独立复算提交、恢复与画面吻合度。仅用本目录证据和原版指纹，不向现有产物写入。"""
from pathlib import Path
import sys,hashlib,json,re
from PIL import Image
import numpy as np
from datetime import datetime
import uuid
root=Path(__file__).resolve().parents[1]
def must(ok,reason):
    if not ok:raise ValueError(reason)
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_frame(sample,actual,cap):
    with Image.open(sample) as a, Image.open(actual) as b:
        must(a.size==b.size,'尺寸漂移')
        a=np.array(a.convert('L'));b=np.array(b.convert('L'))
    x,y=a[cap[0]:cap[1]]>160,b[cap[0]:cap[1]]>160
    iou=float(np.count_nonzero(x&y)/max(np.count_nonzero(x|y),1))
    mae=float(np.mean(np.abs(a.astype(np.int16)-b)))
    must(iou>.90 and mae<6,f'中帧画面与样帧偏差过大 {actual} {iou} {mae}')
    return {'字幕交并比':round(iou,5),'亮度平均绝对误差':round(mae,4)}
def main(bid):
    must(re.fullmatch('版[0-9]{8}日[0-9]{6}时[a-f0-9]{8}',bid),'批次号不规范')
    base=root/'成片'/bid;rec=root/'运行记录'/bid
    must(base==base.resolve() and rec==rec.resolve(),'路径违规')
    spec=load(rec/'任务.json')
    must(digest(rec/'任务.json')==(rec/'任务摘要.txt').read_text().strip(),'清单漂移')
    prod=spec['版本']['程序']
    must(all(digest(root/k)==v for k,v in prod.items()),'生产脚本变化')
    inputs=load(root/'资料/输入锁.json')
    must(all(digest(root.parents[1]/k)==v for k,v in inputs.items()),'原件变化')
    logs=[json.loads(line) for p in sorted(rec.glob('*/运行.log')) for line in p.read_text().splitlines()]
    commits=[l for l in logs if l['事件']=='提交']
    starts=[l for l in logs if l['事件']=='开始']
    skips=[l for l in logs if '跳过编码' in l['事件']]
    must(sum(l['事件'].startswith('按测试参数') for l in logs)==1,'缺少中断证据')
    must(len(commits)==len(starts)==3 and len({l['画幅'] for l in commits})==3,'重复提交或缺少画幅')
    must(len([l for l in logs if l['事件']=='完整解码复验通过'])>=3,'尚无成片复验')
    must(all(l['尝试']==1 for l in starts),'重试次数不符')
    stats={'时间':datetime.now().astimezone().isoformat(timespec='seconds'),'批次':bid,'核准输入数':len(inputs),'原件摘要一致':True,
           '生产摘要一致':True,'交叉核对脚本':digest(Path(__file__)),'提交数':len(commits),'跳过数':len(skips),
           '生产采样峰值字节':max(l.get('采样峰值字节',0) for l in logs),'结果':{}}
    ref=next(root.parents[1]/k for k in inputs if k.endswith('/字幕.json'))
    sub=load(ref)
    done=load(rec/'完成.json')
    for k in ['横屏','竖屏','方屏']:
        d=base/k
        q=load(d/'质检.json')
        manifest=load(d/'提交.json')
        must(all(digest(d/p)==sha for p,sha in manifest['文件'].items()),'提交文件变化')
        must(q==done['技术检查'][k] and q['通过'] and all(q['检查'].values()),'质检结论不一致')
        t=load(d/'时间戳.json')
        must(t['视频时基']=='1/90000' and t['视频帧']==[[i*3750,3750] for i in range(1064)],'时码错误')
        must(t['音频包']==load(base/'横屏/时间戳.json')['音频包'],'跨版音频不符')
        copy=load(d/'复核资料/字幕.json')
        for x in copy:x['text']=x['text'].replace('\n','')
        must(copy==sub,'逐字或字幕时间漂移')
        vid=d/'为什么会有四季.mp4'
        mm=[l for l in commits+skips if l['画幅']==k]
        must(len(mm)>=2 and all(l['摘要']==digest(vid) and l['修改纳秒']==vid.stat().st_mtime_ns for l in mm),'恢复改变成品')
        result={'编码或复制次数':1,'恢复时文件和时间未变':True,'提交文件数':len(manifest['文件']),'字节':vid.stat().st_size,
                '时戳与音轨一致':True,'字幕逐字与定时一致':True,'摘要':digest(vid)}
        if k!='横屏':
            sample=next(s for s in sorted((root/'复核').glob('样帧'+k+'版*'),reverse=True)
                if (s/'版本.json').exists() and all(load(s/'版本.json')['程序'][p]==prod[p] for p in prod if p.endswith('.jsx')))
            pairs=[]
            for f in q['逐镜首中末帧'][1::3]:
                out=next((d/'逐镜抽帧').glob(f'第*镜中帧{f:04}.jpg'))
                pairs.append({'帧':f,**check_frame(sample/f'样帧{f}.png',out,(1435,1650) if k=='竖屏' else (808,982))})
            result.update({'样帧目录':sample.name,'十镜比对':pairs})
        else:
            must(digest(vid)==next(v for p,v in inputs.items() if p.endswith('/成片.mp4')),'横屏与定版不符')
        stats['结果'][k]=result
    must((root/'测试/并发拒绝.log').read_text().strip().endswith('退出码 2'),'缺少单路锁证据')
    stats['双倍样帧']={}
    for k,size in [('横屏',(3840,2160)),('竖屏',(2160,3840)),('方屏',(2160,2160))]:
        s=sorted((root/'复核').glob('双倍样帧'+k+'版*/样帧247.png'))[-1]
        with Image.open(s) as im:
            must(im.size==size and im.format=='PNG','双倍样帧尺寸异常');im.verify()
        stats['双倍样帧'][k]={'图片':str(s.relative_to(root)),'尺寸':list(size),'摘要':digest(s)}
    path=root/'测试'/('交叉核对'+uuid.uuid4().hex[:10]+'.json')
    with path.open('x') as f:json.dump(stats,f,indent=2,ensure_ascii=False)
    print('交叉核对通过',path)
if __name__=='__main__':main(sys.argv[1])
