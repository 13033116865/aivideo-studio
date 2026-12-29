"""只处理定版清单指定的任务。所有外部证据均只读。"""
import re, hashlib, json, os, subprocess, io
from pathlib import Path
from PIL import Image, ImageStat
本页 = Path(__file__).resolve().parents[1]
根 = 本页.parent
上轮 = 根/'交付成果/分类制作/六主题看片页.html'
研读类 = ('开源解说','数据解析')
专题 = ('平均半径','公转周期',*研读类,'四季改稿')
分发 = 根/'主题制作/记录/分发2026122701362130c2d341.json'
金星 = '任务2297fea233d2f00af47e484cbd9860f5'
class 拒收(ValueError): pass
def 需(值, 理由):
    if not 值: raise 拒收(理由)
def 正规(p):
    需(p.is_relative_to(根) and '..' not in p.parts and p.resolve()==p and p.is_file(), '证据缺失或出现路径跳转 · '+p.name)
    需(0<p.stat().st_size<=160*1024**2,'证据大小异常 · '+p.name)
    return p
def 内容(p):
    需(正规(p).stat().st_size<8*1024**2,'文本文件过大')
    return p.read_bytes()
def 唯一(pairs):
    需(len(dict(pairs))==len(pairs),'回执有重复字段')
    return dict(pairs)
def 读(p):
    return json.loads(内容(p),object_pairs_hook=唯一)
def 指纹(p):
    with 正规(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def 摘要(b):
    return hashlib.sha256(b).hexdigest()
def 相对(p):
    return os.path.relpath(正规(p),本页)
def 核清单(d,a,必要):
    需(isinstance(a,dict) and set(必要)<=a.keys() and len(a)<=160,'文件摘要清单不全')
    for n,h in a.items():
        需(n and Path(n).name==n and n not in ('.','..'),'清单路径越界')
        需(指纹(d/n)==h,'文件摘要不符 · '+n)
def 核质检(q):
    items=q['检查']
    需(q['通过'] is True and isinstance(items,dict) and 0<len(items)<=80 and
      all(type(k) is str and k and v is True for k,v in items.items()),'技术质检未全部通过')
    return list(items)
def 核时间轴(t,s):
    需(t.get('帧率',24)==24 and type(t['总帧']) is int and 0<t['总帧']<=3600,'帧率或总帧数不符')
    ms=lambda n:round(n*1000/24)
    def 时码(n):
        x=ms(n)
        return f'{x//3600000:02}:{x//60000%60:02}:{x//1000%60:02},{x%1000:03}'
    块=s.strip().split('\n\n')
    需(1<=len(t['镜头'])==len(块)<=16,'字幕条数与镜头不符')
    seq=[]; pos=0
    for i,(m,block) in enumerate(zip(t['镜头'],块),1):
        需(type(m['首帧']) is int and m['首帧']==pos and type(m['帧数']) is int and m['帧数']>0,'时间轴不连续')
        end=pos+m['帧数']; caption=m['字幕']
        if isinstance(caption,dict):
            需((caption['startMs'],caption['endMs'])==(ms(pos),ms(end)),'字幕毫秒与时间轴不符')
            caption=caption['text']
        需(isinstance(caption,str) and 0<len(caption)<=100 and
          block==f'{i}\n{时码(pos)} --> {时码(end)}\n{caption}','字幕编号、正文或起止时码不符')
        seq.append(dict(start=pos/24,end=end/24,frame=pos+m['帧数']//2,text=caption,
                        title=m.get('标题') or m.get('构图') or f'第{i}镜'))
        pos=end
    需(pos==t['总帧'],'末镜与成片时长不符')
    return seq
def 行星(k,p,d,a,t,q):
    n=d.name
    b=根/'自主选题/制作任务'/n
    r=读(b/'成片验收.json'); u=读(b/'策划验收.json')
    选,研,分,核=[读(f) for f in (b/'选题.json',b/'研究.json',b/'分镜.json',d/'分镜核对.json')]
    for f in ('选题.json','研究.json','分镜.json','脚本.json'):
        需(u['文件'][f]==指纹(b/f),'策划摘要不符 · '+f)
    需(r['交付摘要']==p['交付摘要'] and r['摘要']==a['摘要'] and r['成片']==a['成片'] and
      r['分镜摘要']==a['分镜摘要']==u['文件']['分镜.json'] and r['字幕摘要']==a['文件']['字幕.srt'] and
      r['质检摘要']==a['文件']['质检.json'] and r['检查项数']==len(q['检查']),'独立成片验收不匹配')
    需(a['技术通过'] is True and a['帧数']==t['总帧']==q['解码帧数'] and a['时长秒']==t['总帧']/24
      and '未评分' in a['人工验收'] and '私用' in a['范围'],'交付状态或帧数不符')
    需(选['指标']==研['指标']==分['指标']==核['指标']==('半径' if k=='平均半径' else '公转周期') and
      选['星球']==研['星球']==分['星球']==核['星球'] and 选['快照']==研['数据版本']
      and 分['研究摘要']==u['文件']['研究.json'] and 研['来源']==核['来源']==分['来源'] and
      分['数值']==研['数值']==核['数值'] and 分['标题']==核['标题']==a['标题'] and 分['镜头']==核['镜头']
      and a['较大']==分['较大'] and str(a['约倍数'])==str(分['约倍数'])==str(u['倍数']),'题目、研究或结论不一致')
    回={'成片':a['成片'],'摘要':a['摘要']}
    需(any(读(f)==回 for f in b.glob('动画第[1-9]次回执.json')),'缺动画返回证据')
    if k=='平均半径':
        需(n==金星 and 选['星球']==['金星','海王星'] and 读(根/'星球动画/运行记录/金星海王星首次返回.json')==回,'金星指定版本不符')
    需(len(分['镜头'])==u['镜头数']==len(t['镜头'])==len(q['逐镜检查']),'镜数不符')
    for m,f,x in zip(t['镜头'],分['镜头'],q['逐镜检查']):
        需(all(m[key]==f[key] for key in ('口播','字幕','构图')) and
          x['抽帧']==m['首帧']+m['帧数']//2,'原分镜或抽帧位置不符')
        m['标题']=f['标题']
    return a['标题'],研['来源'],a['口径']+'。星体与运动为示意，旁白为本机合成。',b/'研究.json',b/'成片验收.json'
def 盲测(d,a):
    b=根/'增量验收/预期封存'
    题=读(b/'盲题.json'); 派=读(根/'主题制作/记录/分发20261227013100cda00fa3.json')
    需(指纹(b/'盲题.json')==内容(b/'盲题.sha256').decode().split()[0] and
      题['任务']==派['依据']['任务']==d.name and 题['题面']==派['主题']==读(d/'分镜核对.json')['主题']
      and 派['状态']=='技术核对通过' and 派['下游退出码']==0 and 派['成片']==a['成片'] and
      派['SHA256']==a['摘要'] and 派['依据']['较大']==a['较大'],'公转盲测题或独立分发回执不符')
def 核分发(p,d,a,t,q,r,data,op,job):
    需(指纹(分发)==p['分发摘要'],'PyYAML 分发摘要不符')
    z=读(分发); b=z['依据']; loc=读(op/'来源定位.json')
    需(z['线路']==z['主题']=='PyYAML' and z['状态']=='技术核对通过' and
      type(z['下游退出码']) is int and z['下游退出码']==0 and
      z['成片']==str((d/'成片.mp4').relative_to(根)) and z['SHA256']==p['成片摘要'] and
      z['帧数']==t['总帧']==683 and z['技术通过项数']==len(q['检查'])==18 and
      z['人工复核']=='待本人完整视听，未评分','PyYAML 分发结果不匹配')
    需(job['操作']=='制作' and job['作品']==a['作品']==d.name and
      loc['在线'] is False and job['快照']==loc['快照']==b['快照']==a['快照']=='快照20261227013232ba9bfb4c' and
      job['摘要']==loc['摘要']==b['快照摘要']==a['来源摘要'] and
      b['仓库']==r['仓库']=='yaml/pyyaml' and b['提交']==loc['提交']==r['提交'] and
      b['标题']==t['题目'] and b['镜头数']==len(t['镜头'])==6 and b['许可']==t['许可']==r['许可']=='MIT'
      and loc['指定入口']==b['入口']==job['入口']==t['入口']=='safe_load' and
      t['路径']==r['路径'] and [i['调用'] for i in r['路径']]==b['调用']==['load','loader.get_single_data']
      and 指纹(op/'研究.json')==指纹(d/'研究.json') and 指纹(op/'研读报告.md')==指纹(d/'研读报告.md'),
      'PyYAML 操作、入口或来源不匹配')
    需(b['基准快照']=='快照2026122701180135665589','非指定基准')
    base=根/'开源研读/资料'/b['基准快照']
    ref=读(base/'资料.json')
    需(摘要(json.dumps(ref,sort_keys=True,ensure_ascii=False,allow_nan=False).encode())==
      内容(base/'校验.txt').decode().strip()==b['基准摘要'] and ref['提交']==data['提交'] and
      ref['仓库']==data['仓库'] and b['文件数']==len(ref['文件'])==len(data['文件'])==10 and
      all(v['文本']==ref['文件'][k]['文本'] for k,v in data['文件'].items()),'同提交基准文件不匹配')

def 研读片(k,p,d,a,t,q):
    yaml=k=='数据解析'
    op=根/'开源研读/运行记录'/('操作20261227013621bc5919f7' if yaml else '操作2026122701304011b75327')
    s=读(op/'状态.json'); job=读(op/'任务.json')
    需(s['完成'] is True and s['操作']==('制作' if yaml else '纠正编码'),'制作操作未完成')
    if not yaml:
        需(job==读(d/'返工依据.json') and job['作品']==a['作品']==d.name and
           job['来源']=='制作2026122701261666e94b9d','编码纠正回执不符')
    files=['研究.json','脚本.json','验收/技术质检.json','字幕.srt','时间轴.json','编码依据.json','实验依据.json']
    if not yaml: files.append('返工依据.json')
    for f in files:
        需(指纹(d/f)==p['证据'][f],'开源解说的定版摘要不符 · '+f)
    需(a['用途']=='本人本机非商业私用' and a['技术通过'] is True and a['人工评分'] is None and
      a['视频']=='成片.mp4' and a['字幕']=='字幕.srt' and a['技术证据']=='验收/技术质检.json'
      and q['成片摘要']==a['视频摘要']==p['成片摘要'] and q['帧数']==t['总帧'],'开源验收不符')
    r=读(d/'研究.json'); e=读(d/'实验依据.json'); z=读(d/'脚本.json')
    需(re.fullmatch(r'快照\d{14}[0-9a-f]{8}',a['快照']) and a['快照']==t['快照'],'快照标识不符')
    snap=根/'开源研读/资料'/a['快照']
    data=读(snap/'资料.json')
    需(摘要(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False).encode())==
      内容(snap/'校验.txt').decode().strip()==r['快照摘要']==a['来源摘要'] and
      data['仓库']==r['仓库']==t['项目']==('yaml/pyyaml' if yaml else 'python-pillow/Pillow') and data['提交']==r['提交']
      and r['提交'][:10]==t['提交'] and 内容(d/'许可全文.txt').decode()==data['文件'][r['许可文件']]['文本'],'快照、许可或版本不符')
    if yaml: 核分发(p,d,a,t,q,r,data,op,job)
    核清单(d/'素材',e['素材'],['本机实截.png'])
    需(指纹(d/'标准输出.txt')==e['标准输出摘要'] and 指纹(d/'复算脚本.txt')==e['脚本摘要']
      and len(z['镜头'])==len(t['镜头'])==len(q['抽帧']) and z['标题']==t['题目'],'本地实测或脚本不符')
    for m,f,x in zip(t['镜头'],z['镜头'],q['抽帧']):
        需(all(m[key]==f[key] for key in ('口播','标题','构图','出处')) and
          m['字幕']['text']==f['字幕']==x['预期字幕'] and x['帧']==m['首帧']+m['帧数']//2,'脚本、时间轴或质检字幕不一致')
    if yaml:
        return t['题目'],r['仓库']+' · '+t['提交'],'MIT 许可。画面含本机语法树检查输出页实截。调用关系来自静态分析，实际运行路径随输入和分支变化。',d/'研究.json',op/'状态.json'
    return t['题目'],r['仓库']+' · '+t['提交'],'本机图像实验与输出页实截。代码说明针对这一版快照，已纠正编码。',d/'研究.json',op/'状态.json'
def 核编号(k,n):
    需(k in 专题 and re.fullmatch(r'制作\d{14}[a-f0-9]{8}' if k in 研读类 else r'任务[a-f0-9]{32}',n),'只接受正式制作或任务编号')
    if k=='四季改稿':
        需(n!='任务ccf51c252df062feb2e490ec3ef90ee0','独立试制不可作为工作台成片')
        from 四季 import 任务
        需(n==任务,'非指定工作台版本')
    if k=='平均半径': 需(n==金星,'非指定半径版本')
    if k=='公转周期': 需(n=='任务7bd4d45b0ba560aeb09d409b421805b6','非指定公转盲测')
    if k=='开源解说': 需(n=='制作202612270130400b9e1274','非指定编码纠正版')
    if k=='数据解析': 需(n=='制作202612270136226bea8572','非指定 PyYAML 版本')
def 核验(k,p):
    n=p['编号']; 核编号(k,n)
    d=根/('开源研读/作品' if k in 研读类 else '星球动画/制作任务')/n
    if k=='四季改稿': d=根/'改稿试制/试制任务'/n
    film=d/'成片.mp4'; qc=d/('验收/技术质检.json' if k in 研读类 else '质检.json')
    需(指纹(d/'交付.json')==p['交付摘要'] and 指纹(film)==p['成片摘要'],'定版交付或成片摘要不符')
    a,t,q=[读(f) for f in (d/'交付.json',d/'时间轴.json',qc)]
    checks=核质检(q)
    需(len(checks)==(22 if k=='四季改稿' else 18 if k in 研读类 else 15),'质检项数变化')
    if k=='四季改稿':
        from 四季 import 核四季,来源
        binding=核四季(p,d,a,t,q)
        extra=('为什么会有四季 · 新稿','四季科普原稿 · 工作台第 2 版','仅首镜改稿，沿用原版研究资料。新稿事实与口播待本人复核。工作台复播已核对，未作人工评分。',来源,d/'时间戳.json')
    elif k in 研读类:
        extra=研读片(k,p,d,a,t,q)
    else:
        需(a['任务']==n and a['成片']==str(film.relative_to(根)) and
           a['摘要']==a['文件']['成片.mp4']==p['成片摘要'],'任务、路径或摘要不符')
        核清单(d,a['文件'],['字幕.srt','成片.mp4','时间轴.json','质检.json','分镜核对.json'])
        if k=='公转周期': 盲测(d,a)
        extra=行星(k,p,d,a,t,q)
    title,origin,scope,source,receipt=extra
    seq=核时间轴(t,内容(d/'字幕.srt').decode('utf-8-sig').replace('\r\n','\n'))
    files=dict(video=film,sub=d/'字幕.srt',source=source,qc=qc,receipt=receipt,delivery=d/'交付.json',timeline=d/'时间轴.json')
    more=dict(overview='验收/分镜总览.jpg',report='研读报告.md',license='许可全文.txt') if k in 研读类 else dict(overview='逐镜检查.jpg')
    if k=='四季改稿': more=dict(overview='十镜总览.jpg')
    for key,path in more.items():
        需(指纹(d/path)==p['附档'][path],'附档摘要不符 · '+path)
        files[key]=d/path
    if k=='数据解析': files['dispatch']=分发
    return dict(name=k,title=title,origin=origin,scope=scope,frames=t['总帧'],shots=seq,checks=checks,
        **({'binding':binding} if k=='四季改稿' else {}),
        urls={key:相对(f) for key,f in files.items()},hashes={key:指纹(f) for key,f in files.items()})
def 解码(a):
    p=正规(本页.parent/a['urls']['video'][3:])
    opts=['-v','error','-protocol_whitelist','file','-f','mov','-threads','2','-i',str(p)]
    probe=subprocess.run(['/opt/homebrew/bin/ffprobe',*opts,'-show_entries',
      'stream=codec_type,codec_name,nb_frames,avg_frame_rate,start_time,duration,width,height,pix_fmt,sample_rate,color_range,color_space','-of','json'],
      timeout=15,capture_output=True,check=True)
    需(not probe.stderr,'探测异常')
    v,s=json.loads(probe.stdout)['streams']
    需((v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['avg_frame_rate'],s['codec_name'],s['sample_rate'])==
      ('h264',1920,1080,'yuv420p','24/1','aac','48000') and int(v['nb_frames'])==a['frames'] and
      (v['color_range'],v['color_space'])==('tv','bt709') and
      all(float(x['start_time'])==0 and abs(float(x['duration'])-a['frames']/24)<.022 for x in (v,s)),'媒体编码、帧数或时长不符')
    picks=[x['frame'] for x in a['shots']]
    select='select='+'+'.join('eq(n\\,%d)'%i for i in picks)
    cmd=['/opt/homebrew/bin/ffmpeg','-nostdin','-xerror','-filter_threads','1','-progress','pipe:2','-nostats',
        *opts,'-map','0:v:0','-map','0:a:0','-f','null','/dev/null','-map','0:v:0','-vf',select,
        '-fps_mode','passthrough','-threads','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    r=subprocess.run(cmd,capture_output=True,timeout=100,check=True)
    log=r.stderr.decode()
    frames=re.findall(r'^frame=\s*(\d+)$',log,re.M)
    size=1920*1080*3
    需(frames and int(frames[-1])==a['frames'] and 'progress=end' in log and
      len(r.stdout)==size*len(picks),'解码帧数或取帧数量异常')
    imgs={}
    for i,shot in enumerate(a['shots']):
        im=Image.frombytes('RGB',(1920,1080),r.stdout[i*size:(i+1)*size])
        thumb=im.resize((320,180),Image.Resampling.LANCZOS)
        需(ImageStat.Stat(thumb.convert('L')).stddev[0]>8,'抽帧疑似空白')
        for key,pic in ([('poster',im),('image',thumb)] if not i else [('image',thumb)]):
            o=io.BytesIO(); pic.save(o,'JPEG',quality=94,subsampling=0)
            data=o.getvalue()
            path='封面/'+a['name']+('封面' if key=='poster' else f'第{i+1:02}镜')+'_'+摘要(data)[:12]+'.jpg'
            imgs[path]=data
            if key=='poster': a['poster']=path
            else: shot['image']=path
    for k,url in a['urls'].items():
        需(url.startswith('../') and 指纹(根/url[3:])==a['hashes'][k],'核验期间文件变更')
    return imgs,dict(流=[v,s],完整解码帧数=int(frames[-1]),解码退出码=r.returncode,取帧位置从零计=picks,
                      图片摘要={n:摘要(b) for n,b in imgs.items()})
