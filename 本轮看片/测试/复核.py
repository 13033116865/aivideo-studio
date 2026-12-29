"""独立读取最终页面指向的核验批次，复查清单、文件、逐项证据和留存原件。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'程序'))
from 生成 import *

def 区分增量(before,now):
    bad=[k for k,record in before.items() if now.get(k)!=record]
    需(not bad,'原件缺失或发生变化，请保留现场核对 · '+str(sorted(bad)[:4]))
    added=sorted(now.keys()-before.keys())
    需(all(k.startswith('主题制作/实产核验/') for k in added),'原件目录出现未核准附档，请核对 · '+str(added[:4]))
    return {k:now[k][0] for k in added}

def 原件复核():
    base=读(本页/'记录/原件起始.json')
    now={}
    for part in base['范围']:
        d=根/part
        需(d.is_relative_to(根) and d.resolve()==d and '..' not in d.parts,'起始清单越界')
        for p in sorted(d.rglob('*')) if d.is_dir() else [d]:
            需(p.resolve()==p,'原件变为链接')
            if not p.is_file(): continue
            # 原始空错误日志是有效保护对象，不参与非空交付证据的判定。
            with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
            now[str(p.relative_to(根))]=[h,p.stat().st_size,p.stat().st_mtime_ns]
    before=base['原件']
    return len(before),sum(not s.startswith('本轮看片/') for s in before),区分增量(before,now)

def 复核():
    raw=内容(入口)
    records=re.findall(r'<script id="catalog" type="application/json">(.+?)</script>',raw.decode())
    需(len(records)==1,'片单数量不符')
    catalog=json.loads(records[0],object_pairs_hook=唯一)
    name=catalog['record']
    需(re.fullmatch(r'记录/收录核验[0-9]{20}\.json',name),'核验记录路径不符')
    log=读(本页/name)
    plan=片单()
    需(摘要(raw)==log['文件摘要'] and log['清单摘要']==指纹(清单) and
       log['生成器']==程序摘要() and log['上轮页摘要']==指纹(上轮) and
       log['人工视听']=='未审，未评分' and log['技术核验通过数']==len(catalog['films'])==5 and
       log['总帧数']==4112 and log['总镜数']==37 and
       set(log['逐项'])==set(plan) and log['逐项']['四季改稿']['状态']=='收录','清单、程序、报告或入口不匹配')
    frames=[594,571,1202,683,1062];items=[]; imgs=views=refs=0
    old,prior,src=留存四片()
    需(catalog['films'][:4]==list(old.values()) and log['四片存档']==src,'四片版本不匹配')
    for i,k in enumerate(x for x in 专题 if plan[x]):
        a=核验(k,plan[k]); r=log['逐项'][k]; built=catalog['films'][i]
        需(r['状态']=='收录' and r['编号']==plan[k]['编号'] and r['标题']==a['title'] and
           r['原件']==a['urls'] and r['原件摘要']==a['hashes'] and r['质检通过项']==a['checks'] and
           r['字幕逐条一致']==len(a['shots']) and r['取帧位置从零计']==[x['frame'] for x in a['shots']] and
           r['解码退出码']==0 and frames[i]==r['完整解码帧数']==a['frames'],'逐片记录不符 · '+k)
        if k=='四季改稿':
            需(r['工作台绑定']==a['binding'] and r['关联证据']==plan[k]['关联证据'],'四季实播依据不匹配')
        else: 需(r==prior[k]|dict(解码记录来源=src),'留存记录变化')
        a['poster']=built['poster']
        for j,shot in enumerate(a['shots']): shot['image']=built['shots'][j]['image']
        previews=资料预览(a)
        需({n:摘要(b) for n,b in previews.items()}==r['预览摘要'],'预览与原文不一致')
        pictures=[a['poster']]+[x['image'] for x in a['shots']]
        需(len(pictures)==len(r['图片摘要']) and set(pictures)==set(r['图片摘要']),'图片集合不符')
        for j,n in enumerate(pictures):
            h=r['图片摘要'][n]
            需(n=='封面/'+k+('封面' if j==0 else f'第{j:02}镜')+'_'+h[:12]+'.jpg','图像名称或指纹不符')
            with Image.open(正规(本页/n)) as im:
                需(im.size==((1920,1080) if j==0 else (320,180)),'图像大小异常')
                im.verify()
        需(a==built,'页面内嵌资料不符 · '+k)
        items.append(a);imgs+=len(pictures);views+=len(previews);refs+=len(a['urls'])
    复查文件(items,log['逐项'])
    stamp=datetime.fromisoformat(log['时间']).strftime('%Y.%m.%d %H:%M')
    需(组页(items,stamp,name)==raw,'按本批重建入口不一致')
    count,outside,added=原件复核()
    return dict(页面摘要=摘要(raw),核验记录=name,核验记录摘要=指纹(本页/name),清单摘要=指纹(清单),
                片数=len(items),逐片帧数=frames,镜数=log['总镜数'],原件链接数=refs,图片数=imgs,
                原文预览数=views,原件及留存文件一致数=count,其中目录外原件数=outside,
                新增核验文件摘要=added,人工视听='待本人完整视听，未评分')

if __name__=='__main__': print(json.dumps(复核(),ensure_ascii=False,indent=2))
