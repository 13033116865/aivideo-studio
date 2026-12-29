"""从统一入口校验每个锚点、落地数据、原件与所有镜头时间；只读。"""
from pathlib import Path
import sys,json,re,hashlib
from html.parser import HTMLParser
from urllib.parse import unquote
base=Path(__file__).resolve().parents[1]
class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a' and 'href' in dict(attrs):self.links.append(dict(attrs)['href'])
def require(value):
    if not value:raise ValueError('入口或时间轴异常')
def run():
    films=json.loads((base/'收录证据.json').read_text())['影片']
    entries=[]
    for file in ['统一入口.html','新片复审.html']:
        page=(base/file).read_text()
        links=Links();links.feed(page)
        require('../五片人审.html' in links.links)
        for s in links.links:
            require(':' not in s and (base/unquote(s.split('#')[0])).is_file())
        if file=='统一入口.html':
            require([x.split('#')[1] for x in links.links if '#' in x]==[f['id'] for f in films])
        elif films:
            require(json.loads(re.search('^const data=(.*);$',page,re.M)[1])['films']==films)
    for f in films:
        for k,path in f['files'].items():
            p=base/path
            require(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==f['hashes'][k])
        shots=f['shots']
        require(shots[0]['start']==0 and shots[-1]['end']==f['ms'] and all(z['end']>z['start'] for z in shots))
        require(all(a['end']==b['start'] for a,b in zip(shots,shots[1:])))
        require(all(round(s['first']*1000/24)==s['start'] for s in shots))
        entries.append({'任务':f['id'],'摘要':f['sha'],'核对文件数':len(f['files']),'核对时码镜数':len(shots),'听写':f['asr']})
    print(json.dumps({'入口及返回链接':True,'真实绑定':entries,'人工评分':None},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
