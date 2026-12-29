"""串行核验本轮全部定版。失败仅记账，成套复查后才替换入口。"""
from 收录 import *
from datetime import datetime
from html import escape
import fcntl, shutil, sys, tempfile

入口=本页/'本轮看片.html'
清单=本页/'定版清单.json'

def 落盘(p,data):
    需(p.is_relative_to(本页) and p.resolve()==p and '..' not in p.parts,'写入位置异常')
    with tempfile.NamedTemporaryFile(dir=本页/'缓存/临时',prefix='待提交',delete=False) as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(f.name,p)

def 程序摘要():
    return {p.name:指纹(p) for p in sorted((本页/'程序').iterdir()) if p.suffix in ('.py','.txt')}

def 资料预览(a):
    # SRT 和 Markdown 可能被浏览器自动下载。仅渲染转义后的原文，保留原件位置和摘要。
    pages={}; a['views']={}
    for key,title in [('sub','字幕'),('report','研读报告'),('license','许可全文')]:
        if key not in a['urls']: continue
        original=a['urls'][key][3:]
        b=内容(根/original)
        需(摘要(b)==a['hashes'][key],'预览来源变化')
        name=escape(a['title']+' · '+title)
        body=escape(b.decode('utf-8-sig'))
        data=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{name}</title><style>
body{{margin:3em auto;padding:0 5%;max-width:960px;background:#10131a;color:#edf1f7;font:16px/1.7 system-ui;overflow-wrap:anywhere}}
h1{{font-size:1.4em;color:#f6c982}}pre{{white-space:pre-wrap;font:15px/1.8 Menlo,monospace;padding-top:1em;border-top:1px solid #394052}}
p{{font-size:13px;color:#b9c3d4}}</style>
<h1>{name}</h1><p>本机私用 · 原文预览 · 不执行链接 · 关闭标签页返回看片</p>
<p>{escape(original)}<br>SHA-256　{摘要(b)}</p><pre>{body}</pre></html>""".encode()
        url='资料预览/'+a['name']+title+'_'+摘要(data)[:12]+'.html'
        a['views'][key]=url; pages[url]=data
    return pages

def 组页(items,stamp,record):
    key='__本地片单__'
    tmpl=内容(本页/'程序/界面模板.txt').decode()
    需(tmpl.count(key)==1,'模板标记异常')
    data=json.dumps(dict(films=items,previous=相对(上轮),date=stamp,record=record),ensure_ascii=False,allow_nan=False,
                    separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return tmpl.replace(key,data).encode()

def 片单():
    plan=读(清单)
    需(set(plan)==set(专题) and all(isinstance(plan[k],dict) and
      {'编号','成片摘要','交付摘要'}<=plan[k].keys() for k in 专题),'仅接受指定五片及对应凭证')
    for k in 专题: 核编号(k,plan[k]['编号'])
    return plan

def 留存四片():
    h=本页/'四片留存.html'
    old=本页/'记录/收录核验20261229154625943155.json'
    需(指纹(h)=='afbe1885319b09fdeadf62bc677084abe8989b54fef425c2ca05f42625de072a' and
       指纹(old)=='756ffe044d9212011e7020a56500faf927ee6639406343f74dffddad4da14b22','四片归档不匹配')
    data=json.loads(re.search(r'<script id="catalog" type="application/json">(.+?)</script>',内容(h).decode())[1])
    需(data['record']==str(old.relative_to(本页)) and len(data['films'])==4,'原入口与记录不配套')
    return {a['name']:a for a in data['films']},读(old)['逐项'],data['record']

def 复查文件(items,report):
    for a in items:
        r=report[a['name']]
        for k,url in a['urls'].items():
            需(url.startswith('../') and 指纹(根/url[3:])==a['hashes'][k],'交付前原件变化 · '+k)
        for name,h in (r['图片摘要']|r['预览摘要']).items():
            需(指纹(本页/name)==h,'图片或预览变化 · '+name)

def 刷新():
    for p in ('记录','封面','资料预览','缓存/临时','程序'):
        d=本页/p
        需(d.is_dir() and d.resolve()==d,'目录异常')
    需(shutil.disk_usage(本页).free>400*1024**2,'可用空间不足')
    now=datetime.now().astimezone()
    batch=now.strftime('%Y%m%d%H%M%S%f')
    path=本页/'记录'/('收录核验'+batch+'.json')
    需(not path.exists(),'同批记录已存在')
    stamp=now.strftime('%Y.%m.%d %H:%M')
    items=[]; report={}; log=dict(时间=now.isoformat(),人工视听='未审，未评分',逐项=report)
    try:
        log.update(清单摘要=指纹(清单),生成器=程序摘要(),上轮页摘要=指纹(上轮))
        plan=片单()
        existing,prior,src=留存四片()
        log['四片存档']=src
        for k in 专题:
            entry=plan[k]
            report[k]=dict(状态='核验未完成',编号=entry['编号'])
            a=核验(k,entry)
            需(not any(x['hashes']['video']==a['hashes']['video'] for x in items),'重复成片')
            if k!='四季改稿':
                saved=existing[k]
                a['poster']=saved['poster']
                for shot,orig in zip(a['shots'],saved['shots'],strict=True): shot['image']=orig['image']
                views=资料预览(a)
                需(saved==a and prior[k]['原件摘要']==a['hashes'] and prior[k]['解码退出码']==0 and
                   prior[k]['预览摘要']=={n:摘要(b) for n,b in views.items()},'前四片内容变化，停止复用')
                report[k]=prior[k]|dict(解码记录来源=src)
                items.append(a)
                print(k,'原件及图片复核，沿用四片批次解码记录')
                continue
            report[k].update(工作台绑定=a['binding'],关联证据=entry['关联证据'])
            images,details=解码(a)
            previews=资料预览(a)
            for name,data in (images|previews).items():
                p=本页/name
                if p.exists(): 需(指纹(p)==摘要(data),'既有图片或预览摘要变化')
                else: 落盘(p,data)
            report[k].update(状态='收录',标题=a['title'],原件=a['urls'],原件摘要=a['hashes'],
                          预览摘要={n:摘要(b) for n,b in previews.items()},字幕逐条一致=len(a['shots']),质检通过项=a['checks'],**details)
            items.append(a)
            print(k,'收录',a['frames'],'帧',len(a['shots']),'镜',len(a['checks']),'项',flush=True)
        需(len(items)==5 and sum(x['frames'] for x in items)==4112,'五片总帧数异常')
        需(核验('四季改稿',plan['四季改稿'])['binding']==items[-1]['binding'],'提交前工作台证据变化')
        html=组页(items,stamp,str(path.relative_to(本页)))
        复查文件(items,report)
        需(log['清单摘要']==指纹(清单) and log['生成器']==程序摘要() and log['上轮页摘要']==指纹(上轮),'核验期间输入变化')
        log.update(文件摘要=摘要(html),技术核验通过数=len(items),总帧数=sum(x['frames'] for x in items),总镜数=sum(len(x['shots']) for x in items))
    except Exception as e:
        log.update(中止=type(e).__name__+' · '+str(e)[:220],入口更新=False)
        落盘(path,(json.dumps(log,ensure_ascii=False,indent=2)+'\n').encode())
        print('已中止，未替换入口。',log['中止'],path.name,file=sys.stderr)
        return 1
    落盘(path,(json.dumps(log,ensure_ascii=False,indent=2)+'\n').encode())
    落盘(入口,html)
    需(指纹(入口)==log['文件摘要'],'落盘页面与记录不符')
    print('本轮看片.html',len(items),'片。核验记录',path.name,'SHA-256',log['文件摘要'],flush=True)
    return 0

if __name__=='__main__':
    with open(__file__,'rb') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: sys.exit('已有刷新任务运行，本次退出')
        sys.exit(刷新())
