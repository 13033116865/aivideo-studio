"""只读原件和技术报告。所有路径以工作室目录为基准。"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime
import re, json, subprocess, os, sys, html
here=Path(__file__).resolve().parent
base=here.parent
old=base.parent
root=old.parent
A=root/'新仓成片/作品/制作202612291906517aba0dac'
B=root/'公转精讲'
job=root/'新仓成片/运行记录/操作2026122919065132b7486b'
def need(ok,why):
    if not ok: raise ValueError(why)
def safe(p):
    need(p.is_relative_to(root) and p.resolve()==p and p.is_file(),f'缺少原件或路径异常 {p.relative_to(root)}')
    return p
def get(p):return json.loads(safe(p).read_text())
def link(p):return '../../'+str(safe(p).relative_to(root))
def digest(p):
    with safe(p).open('rb') as fh:
        h=sha256()
        while chunk:=fh.read(1048576):h.update(chunk)
    return h.hexdigest()
def js(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
def plain(v):return json.dumps(v,ensure_ascii=False,indent=2)+'\n'
def ms(s):
    need(re.fullmatch(r'\d\d:\d\d:\d\d,\d{3}',s),'字幕时间格式错误')
    a,b,c,d=map(int,re.split('[:,]',s))
    return ((a*60+b)*60+c)*1000+d
def timeline(t,srt,planet):
    axis=get(t);seq=axis['镜头']
    blocks=safe(srt).read_text(encoding='utf-8-sig').strip().split('\n\n')
    need(len(seq)==len(blocks)==(19 if planet else 9) and axis.get('帧率',24)==24,'字幕条数或帧率不符')
    shots=[];total=0
    for i,(z,part) in enumerate(zip(seq,blocks,strict=True),1):
        idx,interval,words=part.split('\n',2)
        start,end=map(ms,interval.split(' --> '))
        need(z['序']==(i if planet else i-1) and total==z['首帧'] and z['帧数']>0 and str(i)==idx,'镜序或帧界不连续')
        total+=z['帧数']
        need(start==round(z['首帧']*1000/24) and end==round(total*1000/24),f'镜 {i} 帧界和字幕时码不符')
        sub=z['字幕']
        if not planet:
            need([start,end]==[sub['startMs'],sub['endMs']],'内嵌字幕时码有误')
            sub=sub['text']
        need(words==sub and z['口播'],f'镜 {i} 字幕或口播缺失')
        shots.append(dict(n=i,start=start,end=end,sub=words,say=z['口播'],label=z['场' if planet else '标题'],first=z['首帧'],frames=z['帧数'],asr=None))
    need(total==axis['总帧'],'帧数有误')
    return shots,total
def checks(q,sha,frames,planet):
    flags=q['检查']
    need(q['通过'] is True and len(flags)>=(22 if planet else 21) and all(v is True for v in flags.values()),'技术报告未通过或检查项不齐')
    need(q['成片摘要']==sha and q['总帧' if planet else '帧数']==frames,'技术报告与原片指纹或帧数不符')
    return len(flags)
def media(p,n):
    raw=subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-threads','1','-protocol_whitelist','file','-show_entries','stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,duration,sample_rate','-of','json',str(safe(p))],timeout=10,stdin=subprocess.DEVNULL)
    v,a=json.loads(raw)['streams']
    need((v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),a['codec_name'],a['sample_rate'])==('h264',1920,1080,'24/1',n,'aac','48000'),'实际媒体流不符')
    need(all(abs(float(x['duration'])-n/24)<.042 for x in [v,a]),'媒体时长不符')
    return [v,a]
def transcripts(sha,p,shots):
    for f in sorted((root/'听写复核/实测记录').glob('批次*/*/逐镜.json'),reverse=True):
        try:
            q=get(f)
            if q.get('演练') is not False or q.get('成片摘要')!=sha or q.get('实测成片')!=str(p.relative_to(root)):continue
            pairs=list(zip(shots,q['镜头'],strict=True))
            if all((a['n'],a['start'],a['end'])==(b['镜'],b['起'],b['止']) and isinstance(b['识别'],str) for a,b in pairs):
                for a,b in pairs:a['asr']=b['识别']
                return f
        except (OSError,KeyError,ValueError,TypeError):continue
def collect(d,planet):
    p=d/'成片.mp4';srt=d/'字幕.srt'
    if planet:
        deliver=d/'制作.json';t=B/'音轨/时间轴.json';src=B/'依据/周期复算.json'
        receipt=B/'记录'/('结束渲染' if d.name=='第1次' else '结束渲染第二次')
        files=sorted(d.glob('核验*/质检.json'),key=lambda x:x.stat().st_mtime_ns)
        need(files,'尚无公转精讲技术报告')
        qc=files[-1];name='公转精讲';tag='公转精讲'+d.name
        hint='核对恒星公转周期、金星三次过线及剩余地球日。注意平均周期示意的适用范围，别将它当作会合预报。'
    else:
        deliver=d/'交付.json';t=d/'时间轴.json';src=d/'研究.json';receipt=job/'状态.json'
        qc=d/'验收/技术质检.json';name='humanize · 两分钟前';tag=d.name
        hint='核对 120 秒、前后方向、分钟与年份的分支及零秒特例。源码推导与实际运行分开判断。'
    q=get(qc)
    need(q['通过'] is True,'质检明确未通过')
    delivery=get(deliver);r=get(receipt);source=get(src)
    shots,n=timeline(t,srt,planet)
    sha=digest(p);count=checks(q,sha,n,planet)
    files=dict(video=p,sub=srt,timeline=t,source=src,qc=qc,delivery=deliver,receipt=receipt)
    if planet:
        need(r['渲染完成'] is True and r['目录']=='成片/'+d.name and delivery['摘要']==sha and delivery['帧数']==n,'制作或结束记录不符')
        need(delivery['版本']['时间轴.json']==digest(t) and delivery['版本']['字幕.srt']==digest(srt)==digest(B/'音轨/字幕.srt'),'制作版本与时轴或字幕不符')
        for a,b in zip(shots,q['分句'],strict=True):
            need((a['n'],a['sub'],a['first'],a['frames'])==(b['序'],b['字幕'],b['首帧'],b['末帧']-b['首帧']+1),'公转逐镜证据冲突')
        title=source['题目'];overview=qc.parent/'十五帧总览.jpg'
    else:
        need(delivery['技术通过'] is True and delivery['视频摘要']==sha and delivery['作品']==d.name and delivery['来源摘要']==source['快照摘要'],'新仓交付不符')
        need([delivery[k] for k in ('视频','字幕','技术证据')]==['成片.mp4','字幕.srt','验收/技术质检.json'],'新仓交付路径不符')
        need(r['动作']=='制作' and r['通过'] is True and get(job/'任务.json')['作品']==tag,'制作任务未成功或编号错误')
        files['script']=d/'脚本.json';script=get(files['script'])
        for a,b in zip(shots,script['镜头'],strict=True):need((a['say'],a['sub'])==(b['口播'],b['字幕']),'脚本错配')
        title=script['标题'];overview=qc.parent/'分镜总览.jpg'
    if overview.is_file():files['overview']=overview
    streams=media(p,n)
    asr=transcripts(sha,p,shots)
    if asr:files['asr']=asr
    hashes={k:digest(v) if k!='video' else sha for k,v in files.items()}
    need(get(qc)==q and get(deliver)==delivery,'收录中报告发生变化')
    return dict(name=name,title=title,id=tag,sha=sha,delivery=hashes['delivery'],qc=count,checks=list(q['检查']),frames=n,
        size=p.stat().st_size,w=1920,h=1080,ms=shots[-1]['end'],domain='新片复审·本机草稿/1',
        hint=hint,files={k:link(v) for k,v in files.items()},hashes=hashes,streams=streams,shots=shots,
        asr='已匹配逐镜听写' if asr else '未找到匹配的听写记录，须本人听审')
def gather():
    films=[];skip=[]
    for dirs,planet in [([A],False),(sorted((B/'成片').glob('第[12]次'),reverse=True),True)]:
        if not dirs:skip.append('公转精讲 · 成片及报告待齐备')
        for d in dirs:
            try:films.append(collect(d,planet));break
            except (ValueError,KeyError,TypeError,OSError,IndexError,subprocess.SubprocessError) as e:
                skip.append(('公转精讲 '+d.name if planet else '新仓成片')+' · 暂不收录 · '+str(e))
    return films,skip
def previous():
    pins={'五片人审.html':'296bf6b625bcec63a3d7c461a3e083a664dce8d26230415020b31e8ac73d05c3','程序/规则.js':'a8af91fa55f73d09cbc29bdd6a2a53de0e54aa1c01a4f3072ffa15a16f315a9f','程序/交互.js':'158b1b60c2a5d7f910e5a4f420bf8db0e76a65b2d996f5d69b464041f7d1da3f','程序/版面.html':'b14e5ca13fab4357c81f9a93601622731f73e7bc1f73dc6dfe15a42e01480dd9'}
    for k,h in pins.items():need(digest(old/k)==h,k+' 已变化，请检查适配')
    previous=json.loads(re.search(r'^const data=(.*);$',(old/'五片人审.html').read_text(),re.M)[1])
    need([a['max'] for a in previous['spec']]==[20,20,15,15,10,10,10],'七维顺序异常')
    return previous['spec'],previous['statement']
def readpart(name):return (old/'程序'/name).read_text()
def build(films,skip):
    spec,statement=previous()
    skiphtml=''.join('<div class="warm box">'+html.escape(s)+'</div>' for s in skip)
    items=''.join('<a class="film" href="新片复审.html#'+f['id']+'"><small>'+html.escape(f['name'])+' · '+str(len(f['shots']))+' 镜</small><h2>'+html.escape(f['title'])+'</h2><p>技术通过待人工　·　'+str(f['qc'])+' 项通过　·　'+('%.3f'%(f['ms']/1000))+' 秒</p><p>'+f['asr']+'</p><b>进入复审 →</b></a>' for f in films)
    index='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'"><title>统一入口 · 本轮人审</title>
<style>body{background:#f3f5f3;color:#173936;font:16px/1.65 -apple-system,"PingFang SC",sans-serif;margin:6vh auto;padding:20px;max-width:920px}a{color:#046557}main{display:grid;gap:15px;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr))}.film{background:white;padding:24px;border:1px solid #d4dfd9;border-radius:16px;text-decoration:none}.film:hover{border-color:#208974}h2{font-size:19px}p,small{font-size:14px;color:#516862}.box{padding:12px;background:#fff1d8;margin:14px 0;overflow-wrap:anywhere}footer{margin:25px 0;display:flex;gap:24px;flex-wrap:wrap}</style>
<small>智能视频工作室　/　离线真人验收</small><h1>本轮人审</h1><p>仅本人本机非商业私用。只收录成片指纹、交付凭据与技术报告相符的版本。</p><main>'''+items+'</main>'+skiphtml+'''<footer><a href="../五片人审.html">回到五片人审 ↗</a><a href="收录证据.json">查看本批证据</a><a href="使用说明.md">使用说明</a></footer></html>'''
    if not films:return index,index
    page=readpart('版面.html').replace('五片人审','新片复审').replace('本轮人审 / 本地草稿','本轮人审 / 新片复审 / 本地草稿').replace('听写差异只供复听','字幕和口播稿不能替代实际听写')
    page=page.replace('<header>','<div class="row"><div class="flex"><a href="统一入口.html">← 统一入口</a><a href="../五片人审.html" target="_blank" rel="noopener">五片人审 ↗</a></div><a href="收录证据.json" target="_blank" rel="noopener">本批核验记录</a></div><header>').replace('</nav>','</nav>'+skiphtml)
    page=page.replace('</style>','''#shots{display:grid;grid-template-columns:repeat(auto-fit,minmax(93px,1fr));max-height:172px;overflow:auto}#shots button{font-size:13px;padding:6px 3px}#shots small{display:block;color:inherit;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}header{margin-top:14px}#asr{margin-top:5px}#films button{justify-content:center}#files{overflow-wrap:anywhere}#hash{display:block}</style>''')
    rules=readpart('规则.js').replace('交付摘要:f.delivery','交付摘要:f.delivery,技术报告摘要:f.hashes.qc,时间轴摘要:f.hashes.timeline,字幕摘要:f.hashes.sub')
    code=readpart('交互.js').replace('本轮人审 / 本地草稿','本轮人审 / 新片复审 / 本地草稿').replace('本轮人审下的','本轮人审 / 新片复审下的')
    code=code.replace("v.poster=f.poster;","").replace('f.files.video.slice(3)','f.files.video.slice(6)').replace("['听写原表',f.asr]","['字幕',f.files.sub],['制作凭据',f.files.delivery],['镜头总览',f.files.overview],['听写原表',f.files.asr]").replace("const a=el('a',txt);","if(!path)continue;const a=el('a',txt);")
    code=code.replace("const img=el('img','');img.src=s.img;img.alt='';b.prepend(img);","b.textContent='镜 '+s.n+' · '+time(s.start).slice(0,5);b.append(el('small',s.label));")
    code=code.replace("const img=el('img','');img.src=film.poster;img.alt='';","").replace('b.append(img,label)','b.append(label)').replace("film.shots.length+' 镜 · '","film.shots.length+' 镜 · '")
    code=code.replace("+(s.flag?'　建议复听':'')","").replace("+'机器听写 · '+s.asr","+(s.asr===null?f.asr:'机器听写 · '+s.asr)")
    code=code.replace("$('hint').textContent=f.hint","$('hint').textContent=f.id+' ｜ '+f.hint")
    code=code.replace('show(0);',"""const chosen=films.findIndex(x=>'#'+encodeURIComponent(x.id)===location.hash);
show(Math.max(0,chosen));""")
    code=code.replace("show(i);msg('保留各片输入", "show(i);location.hash=encodeURIComponent(f.id);msg('保留各片输入")
    code+="""
window.onhashchange=()=>{
 const next=films.findIndex(x=>'#'+encodeURIComponent(x.id)===location.hash);
 if(next>=0&&next!==active){if(ready())show(next);else location.hash=encodeURIComponent(f.id)}
};
"""
    obj=dict(films=films,spec=spec,statement=statement)
    return index,page.replace('/*规则*/',rules).replace('/*数据*/',js(obj)).replace('/*交互*/',code)
def main():
    films,skip=gather()
    for f in films:print(f['id'],f['sha'],len(f['shots']),f['ms'],f['qc'],f['asr'])
    for s in skip:print(s)
    index,page=build(films,skip)
    outputs={'统一入口.html':index,'新片复审.html':page,'收录证据.json':plain(dict(仅限本人本机非商业私用=True,自动发布=False,人工评分=None,未收录=skip,影片=films))}
    if '--核验' in sys.argv:
        for name,val in outputs.items():need(safe(base/name).read_text()==val,'现场变化或文件不一致 '+name)
        need(films,'无通过的成片')
        print('已核验',digest(base/'新片复审.html'))
    elif '--生成' in sys.argv:
        if (base/'收录证据.json').exists():
            existing=get(base/'收录证据.json')['影片']
            need(all(any(a==b for a in films) for b in existing),'原批次已变化，不覆盖既有证据')
        for name,val in outputs.items():
            p=base/name
            need(not p.is_symlink() and (not p.exists() or p.stat().st_nlink==1),'拒绝链接')
            if not p.exists() or p.read_text()!=val:p.write_text(val)
    elif len(sys.argv)!=1:raise SystemExit('参数为 --核验 或 --生成')
if __name__=='__main__':main()
