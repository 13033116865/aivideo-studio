from pathlib import Path
from html.parser import HTMLParser
import json,hashlib,os
base=Path(__file__).resolve().parents[1]
os.chdir(base)
def read(p):return json.loads(Path(p).read_text())
def need(x,k):
    if not x:raise ValueError(k)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.href=[];self.ids=[];self.buttons=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if 'href' in a:self.href.append(a['href'])
        if 'data-file' in a:self.buttons.append(a)
        need(tag not in ('form','input','textarea','select','iframe'),'不应有打分输入或嵌入页')
obs=Path('测试记录/实播yXfdZN')
for row in (obs/'摘要.txt').read_text().splitlines():
    h,path=row.split('  ');need(sha(path)==h,path)
q=read(obs/'观测.json')
need(q['通过'] and len(q['结果'])==3 and not q['网页外链资源数'] and q['人工总分'] is None,'实播状态')
for z in q['结果']:
    a,b=z['期望毫秒']
    need(z['通过'] and abs(z['定位毫秒']-a)<=80 and abs(z['停止毫秒']-b)<=80 and z['视频帧回调数']>=3 and z['再次取样']==[True,z['停止毫秒']],'定位与停止')
c=Links();c.feed(Path('双片回听.html').read_text())
for x in c.href:
    file,_,anchor=x.partition('#')
    if not file:need(anchor in c.ids,x)
    else:need(':' not in file and Path(file).is_file() and Path(file).resolve().is_relative_to(base.parents[1]),x)
needs=[]
for name in ['新仓','公转']:
    d=read(name+'逐镜.json')
    need(d['人工总分'] is None and d['人工评价'] is None and not d['自动发布'] and not d['复听推理次数'],'评分或调用')
    for x in d['镜头']:
        need(x['波形']['有效毫秒']>=80 and x['字幕减镜界毫秒']==[0,0] and min(x['声界留白毫秒'])>=0 and x['复听'] is None,'声界或字幕')
        for t in (x,x['短段']):
            if t:needs.append(('../../'+d['实测成片'],t['起'],t['止']))
    if name=='公转':
        need('三点零六圈,只过了三个新年' in d['镜头'][14]['识别'],'新年')
    else:need('领秒' in d['镜头'][7]['识别'] and '零秒' in d['镜头'][7]['参考'],'零秒疑点未保留')
need(needs==[(a['data-file'],int(a['data-start']),int(a['data-stop'])) for a in c.buttons] and len(needs)==46,'回听链接')
print(json.dumps(dict(通过=True,原片数=2,全镜=28,短段=18,实播=3,零秒疑点保留=True,三个新年盲听匹配=True,已核链接=len(c.href),人工总分=None,实播摘要=sha(obs/'观测.json'),原清单摘要=sha('../../本轮人审/新片复审/收录证据.json')),ensure_ascii=False,indent=2))
