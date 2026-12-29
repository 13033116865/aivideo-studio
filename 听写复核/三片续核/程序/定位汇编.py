"""只读封存、单镜标注和原件，输出到本目录上一级。不推理、不回写上游。"""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from html import escape
import json, hashlib, sys, re
base=Path(__file__).resolve().parents[1]
root=base.parents[1]
assert base==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核/三片续核')
sources=[
 ('公转','批次20261229154242419267d476标注9131b829','任务7bd4d45b0ba560aeb09d409b421805b6'),
 ('Pillow','批次20261229154431a0dbe3f14b标注722e9f5e','制作202612270130400b9e1274'),
 ('PyYAML','批次20261229154441a6c1195046标注dd72914f','制作202612270136226bea8572')]
# 起止为毫秒。重点段是含上下文的播放窗口，各列 ASR 原文由封存读取。
notes=[
 ('星名','整轨把“凭”写成“平”。单镜的“精心”“水”对应“金星”“谁”，留意前后鼻音和声调。金星整轨约 2.080–2.400 秒。',None),
 ('天数','“需 / 虛”同音。单镜把金星写作“京興”。整轨 7.680–9.320 秒及单镜都是 224.7 天。',[7050,9540]),
 ('天数','11.760–13.020 秒识别为 687 天。与本地记录取整一致。“需 / 虛”同音。',None),
 ('优先听','“两只秒表”在整轨末尾写成“兩支錶錶”，局部为“两只鸟表”。约 15.320–15.800 秒听“秒”的声母及“表”有没有重复。',[14600,16080]),
 ('倍数','18.680–19.660 秒是 3.06 倍。火星周期除以金星周期约为 3.0573，需保留小数点后的零。',[18200,19980]),
 ('结论','结论为火星的公转周期更长。整轨经繁简和标点处理后与口播相同。',None),
 ('同音','“横图 / 恒图”同音，语境指横向图片。',None),
 ('数字','宽“一千二”是口语简写，旧规则算成 1002。整轨及单镜均写成 1200，与 SRT 和实验一致。宽约 5.140 秒，高约 6.300 秒，方形边长约 8.000 秒。原 / 圆、边 / 编同音。',[4560,6950]),
 ('裁切','1200 减去居中的 600，左右各去掉 300 像素。整轨数字一致。',None),
 ('尺寸','17.720–19.460 秒“乘”记作 ×。宽 480，高 240，保留了 2 比 1 的宽高比。',None),
 ('补边','目标高 480，现高 240，相差 240，上下各补 120 像素。',None),
 ('中英对照','fit 对应裁切，pad 对应补边。原口播按第一行、第二行用中文说明。“第一”的词界跨镜早 453 毫秒，镜内声界在 26.463 秒。请听句首及“行”是否读 háng。',[26333,29600]),
 ('中英对照','pad 先调用 contain。稿中依次用“补边函数”“等比缩放函数”解释。源码 / 元码、补边 / 补编同音。英文在字幕中，不要求照拼。',None),
 ('优先听','39.700–40.340 秒“逐像素”写成“主向速”，单镜为“竹像素”。41.320–41.620 秒的“补边”又写成“补编 / 不變”。请核实声调和断词。',[39310,42240]),
 ('同音','边缘 / 编源、补边 / 补编同音。结论是边缘有信息时选补边。',None),
 ('术语','标题含 PyYAML 与 safe_load，口播只提出中文问题。原稿没有安排拼读英文。',None),
 ('数字','5.360 秒附近两次均识别为“六个模块”。初筛未把孤立的“六”转为 6。本地记录是抽取 6 个模块。',None),
 ('优先听','117 和 125 对应 safe_load 定义和调用 load 的行号。两次都写“型”。代码的“行”读 háng，请重点听 10.100–10.380、12.260–12.820 秒。',[8930,13000]),
 ('优先听','81 是 load 调用 loader.get_single_data 的行号。14.420–14.840 秒“函数 / 寒樹”同音。15.840–16.240 秒“行”整轨为“型”，单镜为“行”，仍需核实 háng。',[13850,16600]),
 ('近音','19.980–20.580 秒“语法树”写成“於法術”。语 / 於声调不同，树 / 術同音。这里是语法树检查，后半句“运行”的“行”读 xíng。',[19400,21150]),
 ('同音','26.980–27.400 秒“对齐 / 對其”同音。这里指先对齐提交号。',None)]
def path(p):
    assert p.is_relative_to(root) and p.resolve(strict=True)==p and p.is_file()
    return p
def digest(p):return hashlib.sha256(path(p).read_bytes()).hexdigest()
def read(p):return json.loads(path(p).read_text())
def rel(p):return str(p.relative_to(root))
def checks(d,obj):
    for n,h in obj.items():assert digest(d/n)==h,n
def ms(n):return f'{n/1000:.3f}'
def interval(pair):return '–'.join(map(ms,pair))
def pairs(nums):return ' / '.join(f'{x:+d}' for x in nums) if nums else '—'
def collect():
    data={'用途':'仅本人本机非商业私用','演练':False,'人工评分':None,'人工评价':None,'自动发布':False,
      '时间':'相对成片起点的毫秒。重点段包含上下文，词界为模型估计。','批次':[],'条目':[]}
    for name,key,task in sources:
        d=base.parent/'标注记录'/key
        done=read(d/'完成.json')
        checks(d,done['文件'])
        a=read(d/'标注.json')
        rawdir=base.parent/'实测记录'/a['源批次']
        seal=rawdir/'封存.json'
        assert digest(seal)==a['源封存摘要']
        checks(rawdir,read(seal)['文件'])
        q=read(rawdir/'汇总.json')
        assert a['核查']['重新解码及比对'] and not a['核查']['重新推理']
        t,=a['条目']
        topic=t['专题']
        mdir=rawdir/topic
        x=read(mdir/'输入绑定.json')
        checks(root,x['指纹'])
        mp=root/x['成片']
        assert digest(mp)==t['成片摘要'] and task==x['任务']==t['任务']
        r=read(mdir/'逐镜.json')
        assert r['原转写摘要']==digest(mdir/'原转写.json') and r['人工总分'] is None and not r['演练']
        assert not r['字幕文字异常镜'] and not r['字幕时码异常镜'] and not r['近静音镜']
        assert not r['词拼接与全文不同']
        if name=='公转':
            b=t['星球依据']
            assert digest(root/b['研究'])==b['研究摘要']
            v,w=map(Decimal,b['原始十进制'])
            nums=[str(n.quantize(Decimal(k),rounding=ROUND_HALF_UP)) for n,k in ((v,'.1'),(w,'1'),(w/v,'.01'))]
            assert nums==['224.7','687','3.06']
            assert all(r['镜头'][j]['规范']['识别']['数字串']==[n] for j,n in zip((1,2,4),nums))
            proof={'天数原值':b['原始十进制'],'金星天数、火星天数、倍数':nums,'依据':b['研究']}
        elif name=='Pillow':
            s=path(mp.parent/'标准输出.txt').read_text()
            assert all(re.search(z,s) for z in (r'1200\s*x\s*600',r'480\s*x\s*480',r'480\s*x\s*240',r'300, 900',r'120 px'))
            assert '1200' in r['镜头'][1]['识别'] and '1200' in r['镜头'][1]['复听']['原文']
            proof={'实验':s,'左右各裁':(1200-600)//2,'上下各补':(480-240)//2,'依据':rel(mp.parent/'标准输出.txt')}
        else:
            s=read(mp.parent/'研究.json')
            p1,p2=s['路径'][:2]
            assert [len(s['模块']),p1['定义行'],p1['行'],p2['行']]==[6,117,125,81]
            proof={'模块数':len(s['模块']),'两处调用':[p1,p2],'依据':rel(mp.parent/'研究.json')}
        data['批次'].append({'片名':name,'任务':task,'批号':a['源批次'],'标注':rel(d),'封存摘要':a['源封存摘要'],
            '原件':x['成片'],'成片摘要':t['成片摘要'],'音轨摘要':r['音频摘要'],'原转写摘要':r['原转写摘要'],
            '镜数':r['镜数'],'同模型复听镜':r['复听镜'],'调用数':q['调用数'],'数值核对':proof})
        for m,u in zip(t['镜头'],r['镜头'],strict=True):
            tag,note,clip=notes[len(data['条目'])]
            assert m['镜界']==m['字幕起止']==[u['起'],u['止']]
            if clip:assert u['起']<=clip[0]<clip[1]<=u['止']
            data['条目'].append({'片名':name,'专题':topic,'镜':m['镜'],'镜界':m['镜界'],'短段':clip,
                '原文':m['原文'],'标签':tag,'复核提示':note,'初筛':m['初筛提示'],'初筛说明':m['初筛说明'],
                '字幕减声界毫秒':m['字幕减声界毫秒'],'字幕减词界毫秒':m['字幕减词界毫秒'],
                '原件':x['成片'],'初筛记录':rel(mdir/'逐镜.json'),'单镜证据':rel(mdir/('单镜复听%d.json'%m['镜'])) if u['复听'] else None})
    assert len(data['条目'])==len(notes)==21
    return data

def render(data):
    cards=[];toc=[];links=[]
    for i,m in enumerate(data['条目']):
        idx=i+1
        title=escape(m['片名'])
        tag=escape(m['标签'])
        if m['镜']==1:
            if i:cards.append('</section>')
            toc.append(f'<a href="#film{idx}">{title}</a>')
            cards.append(f'<section id="film{idx}"><h2>{title}<span> / {sum(n["片名"]==m["片名"] for n in data["条目"]):02d} 镜</span></h2>')
        if tag=='优先听':links.append(f'<a href="#row{idx}">{title} {m["镜"]:02d}</a>')
        def button(pair,txt):
            label=f'{title} · 第 {m["镜"]} 镜 · {txt}'
            return (f'<button data-file="../../{escape(m["原件"])}" data-label="{label}" data-start="{pair[0]}" data-stop="{pair[1]}" '
                f'aria-label="{label} {interval(pair)} 秒">{txt} <time>{interval(pair)}</time></button>')
        a=m['原文']
        texts=''.join(f'<dt>{k}</dt><dd>{escape(a[k])}</dd>' for k in ['口播参考','外置字幕','整片','单镜'] if k in a)
        body=button(m['镜界'],'整镜')+(button(m['短段'],'重点') if m['短段'] else '')
        note=escape(m['复核提示'])
        brief=escape(' · '.join(m['初筛']+m['初筛说明']) or '未触发初筛')
        cards.append(f'''<article id="row{idx}"><div class="line"><b>第 {m["镜"]:02d} 镜</b><span class="tag reveal">{tag}</span></div>
<div class="play">{body}</div><div class="reveal"><p>{note}</p><details><summary>对照口播、字幕与听写原文</summary>
<dl>{texts}</dl><small>{brief}<br>字幕减声界 {pairs(m["字幕减声界毫秒"])} ms　·　减词界 {pairs(m["字幕减词界毫秒"])} ms</small></details></div></article>''')
    cards.append('</section>')
    return path(base/'程序/回听模板.html').read_text().replace('<!--目录-->',''.join(toc)).replace('<!--重点-->',''.join(links)).replace('<!--逐镜-->','\n'.join(cards))
def main():
    data=collect()
    results={'逐镜定位.json':json.dumps(data,ensure_ascii=False,indent=2)+'\n','三片回听.html':render(data)}
    for name,body in results.items():
        if sys.argv[1:]==['核对']:
            assert path(base/name).read_text()==body,name
        else:
            assert sys.argv[1:]==['新建']
            with (base/name).open('x') as f:f.write(body)
    print('原件与封存一致，整镜',len(notes),'重点',sum(bool(m[-1]) for m in notes))
if __name__=='__main__':main()
