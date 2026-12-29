"""以封存的五页为来源，仅生成平行副本。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 补验 import B, H, T, cases, plan, read, sha
from html import escape
import re, json
assert sys.argv[1:] in (['新建'],['核对'])
create=sys.argv[1]=='新建'
def save(p,s):
    if create:
        with p.open('x') as f:f.write(s)
    else:
        assert p.read_text()==s
def main():
    idx={}
    js=(B/'程序/播放.js').read_text()
    notes=read(T.parent/'逐镜定位.json')['条目']
    assert sha(T.parent/'逐镜定位.json')==read(T.parent/'交付核查.json')['逐镜定位摘要']
    for name,(key,order) in cases.items():
        a=plan(name,True)
        src=Path(a['page'])
        original=src.read_text()
        label={'方图':'Pillow 方图','调用':'PyYAML 调用','公转':'金星与火星','半径':'金星与海王星','旧六片':'旧六片'}[name]
        s=original.split('<script>')[0].replace('逐镜回听',label+' · 回听').replace('playsinline','playsinline disableremoteplayback disablepictureinpicture')
        s=s.replace('header{position:sticky;', 'header{z-index:1;position:sticky;')
        s=s.replace('</style>','section{scroll-margin-top:44vh}section:target{outline:2px solid #b48a40} a{color:#075c52}</style>')
        parts=s.split('<section>')
        assert len(parts)==len(a['rows'])+1
        body=[parts[0]]
        nav=[]
        for i,(part,m) in enumerate(zip(parts[1:],a['rows'],strict=True),1):
            if m['num']==1:nav.append(f'<a href="#镜{i}">{escape(m["topic"])}</a>')
            hits=[r for r in notes if r['专题']==m['topic'] and r['镜']==m['num'] and r['原件']==str(Path(m['file']).relative_to(H.parent))]
            if hits:
                t,=hits
                part=part.replace('<p><strong>', '<p>'+escape(t['复核提示'])+'</p><p><strong>初筛提示　')
            body.append(f'<section id="镜{i}">'+part)
        body[0]+='<nav>片目　'+'　'.join(nav)+f'　·　<a href="#镜{order[0]}">优先回听</a></nav>'
        html=''.join(body)+'<script>\n'+js+'</script></html>\n'
        assert re.findall('<button .*?</button>',original)==re.findall('<button .*?</button>',html)
        dest=B/'独立页'/(name+'.html')
        save(dest,html)
        idx[name]={'原记录':key,'封存原页':sha(src),'修订':sha(dest),'镜数':len(a['rows']),'播放程序':sha(B/'程序/播放.js')}
    save(B/'页面清单.json',json.dumps(idx,ensure_ascii=False,indent=2)+'\n')
    print('独立页',len(idx),'镜数',sum(i['镜数'] for i in idx.values()))
if __name__=='__main__':main()
