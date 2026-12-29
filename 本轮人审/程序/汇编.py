"""只读核对收录、定版、时间轴和现有听写，构建离线页。"""
import ast,json,hashlib,os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
base=here.parent
os.chdir(base.parent)
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def js(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
def need(ok,why):
    if not ok:raise ValueError(why)
def literal(name):
    return next(ast.literal_eval(n.value) for n in ast.parse(Path('质量评测/程序/评审.py').read_text()).body
                if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')==name)
roles=literal('职责')
need(list(roles)=='叙事与脚本 视觉表现 镜头和剪辑 信息准确性 旁白和音频 字幕和排版 整体节奏'.split(),'维度变化')
spec=[dict(name=n,max=m,role=r,action=a) for (n,(r,a)),m in zip(roles.items(),[20,20,15,15,10,10,10])]
need(sha('本轮看片/定版清单.json')=='ccfe1575b56b6acd729668633c7468552b4527da8b5d97a15c4b0e04905fc4c7','定版清单变更')
need(sha('本轮看片/记录/收录核验20261229161536382447.json')=='ed90088787e6f3bef32e50f83721dfa9587e21deb3cff42016f6ae01c4c8647c','原收录记录变化')
manifest=read('本轮看片/定版清单.json')
records=read('本轮看片/记录/收录核验20261229161536382447.json')['逐项']
rows=[
('平均半径','星球半径','202612270127226d0681e487/星球','核对平均半径、单位和倍数。听星名及第 4 镜「尺子量」。'),
('公转周期','公转周期','20261229154242419267d476/星球','核对金星与火星公转天数、倍数和近似值。第 4 镜听「秒表」。'),
('开源解说','Pillow 方图','20261229154431a0dbe3f14b/方图','对照实验尺寸、裁切和补边结果。第 8 镜听「逐像素」「补边」。'),
('数据解析','PyYAML 调用','20261229154441a6c1195046/调用','核对代码版本、调用链和行号。第 3、4 镜听 117、125、81 后的「行」是否读 háng。'),
('四季改稿','四季新稿','202612291614126e18411186/改稿','第 2 版修订 9。原研究只供追溯，另核首镜南北半球、倾角与昼长。复听第 3、6、7 镜。')]
films=[]
for key,short,batch,hint in rows:
    m=manifest[key]; r=records[key]; paths=r['原件']
    def src(k):return Path('本轮看片')/paths[k]
    need(r['状态']=='收录' and r['编号']==m['编号'] and r['解码退出码']==0 and r['字幕逐条一致'],key)
    for k,p in paths.items():
        need(src(k).resolve().is_relative_to(Path.cwd()) and sha(src(k))==r['原件摘要'][k],(key,k))
    for p,d in r['图片摘要'].items():need(sha(Path('本轮看片')/p)==d,p)
    for field,k in [('成片摘要','video'),('交付摘要','delivery')]:need(m[field]==r['原件摘要'][k],field)
    qc=read(src('qc'))
    need(qc['通过'] is True and all(x is True for x in qc['检查'].values()) and set(qc['检查'])==set(r['质检通过项']),key)
    report=f'听写复核/实测记录/批次{batch}/逐镜.json'
    a=read(report)
    need(a['任务']==m['编号'] and not a['演练'] and a['成片摘要']==m['成片摘要'] and Path(a['实测成片']).samefile(src('video')),batch)
    def image(name):
        return '../本轮看片/'+next(p for p in r['图片摘要'] if p.startswith('封面/'+key+name+'_'))
    shots=[]; nf=0
    for i,(s,b) in enumerate(zip(read(src('timeline'))['镜头'],a['镜头'],strict=True),1):
        need(s['首帧']==nf and b['镜']==i and abs(b['起']-nf*1000/24)<1,(key,i))
        nf+=s['帧数']
        sub=s['字幕'] if isinstance(s['字幕'],str) else s['字幕']['text']
        need(abs(b['止']-nf*1000/24)<1 and sub==b['实际字幕']['字'],(key,i,sub,b['实际字幕']))
        shots.append(dict(n=i,start=b['起'],end=b['止'],img=image(f'第{i:02d}镜'),sub=sub,say=b['参考'],asr=b['识别'],flag=i in a['复听镜']))
    stream=r['流'][0]
    need(stream['avg_frame_rate']=='24/1' and nf==int(stream['nb_frames'])==r['完整解码帧数'],key)
    films.append(dict(name=short,title=r['标题'],id=m['编号'],sha=m['成片摘要'],delivery=m['交付摘要'],size=src('video').stat().st_size,
        domain='本轮人审·私用草稿/1',qc=len(qc['检查']),w=stream['width'],h=stream['height'],ms=shots[-1]['end'],files=paths,
        asr='../'+report,asrHash=sha(report),poster=image('封面'),hint=hint,shots=shots))
    print(short,m['编号'],nf,len(shots),len(qc['检查']),m['成片摘要'])
need(len({f['sha'] for f in films})==5 and sum(len(f['shots']) for f in films)==37,'定版集合变化')
if '--核对数据' in sys.argv:sys.exit()
html=(here/'版面.html').read_text().replace('/*规则*/',(here/'规则.js').read_text()).replace('/*交互*/',(here/'交互.js').read_text()).replace('/*数据*/',js(dict(films=films,spec=spec,statement=literal('真声明'))))
page=base/'五片人审.html'
if '--核验' in sys.argv:need(html==page.read_text(),'页面不匹配')
else:page.write_text(html)
print('五片人审.html',sha(page))
