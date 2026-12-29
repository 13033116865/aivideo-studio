"""只读原始 HTML 快照，不导入生产端解析器、行星常量或模型。"""
import re, html, hashlib, json
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path as P
from datetime import datetime

根=P(__file__).resolve().parents[1]
本处=根/'增量验收'
库=根/'自主选题/资料快照/定版'
定版='c7a6989c5f8e5cc498d77edc0cc35626641d4c7ae9bcc8d55881d22737c8eabc'
首号='任务2297fea233d2f00af47e484cbd9860f5'
def 需(ok,why):
    if not ok: raise ValueError(why)
def 时():return datetime.now().astimezone().isoformat(timespec='microseconds')
def 哈(b): return hashlib.sha256(b).hexdigest()
def 指(p):
    需(p.resolve(strict=True)==p.absolute() and p.is_file(),'拒绝重定向或非文件')
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def 读(p):
    需(p.resolve(strict=True)==p.absolute() and 0<p.stat().st_size<3000000,'资料文件异常')
    def 去重(pairs):
        d=dict(pairs)
        需(len(d)==len(pairs),'重复键')
        return d
    return json.loads(p.read_bytes(),object_pairs_hook=去重)
def 写(p,v):
    需(p.parent.resolve()==p.absolute().parent and p.absolute().is_relative_to(本处),'拒绝越界')
    with p.open('x',encoding='utf8') as f:
        f.write((v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False))+'\n')
def 任务(题):return '任务'+哈(('短片一版\n'+定版+'\n'+题).encode())[:32]
def 表(p):
    rows=re.findall(r'<tr\b[^>]*>(.*?)</tr>',(库/p).read_text(),re.I|re.S)
    return [[' '.join(html.unescape(re.sub('<[^>]+>',' ',s)).split()) for s in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',row,re.I|re.S)] for row in rows]
def 展示(n,d):return format(n.quantize(D(d),rounding=ROUND_HALF_UP).normalize(),'f')
def 复算(星,项):
    需(指(库/'清单.json')==定版,'快照版本有变')
    docs=读(库/'清单.json')
    需(len(docs)==4 and docs['行星参数']['网址']=='https://ssd.jpl.nasa.gov/planets/phys_par.html' and docs['时间单位']['网址']=='https://ssd.jpl.nasa.gov/astro_par.html','来源不符')
    for k,x in docs.items():
        p=库/(k+'.txt')
        需(p.stat().st_size==x['字节'] and 指(p)==x['摘要'],'快照残缺')
    tab=表('行星参数.txt')
    需(['Mean Radius','Radius of a sphere with the equivalent volume of the planet.'] in tab,'半径口径')
    需(any(row[:3]==['Julian year','y','365.25 d'] for row in 表('时间单位.txt')),'儒略年口径')
    名=dict(zip('水星 金星 地球 火星 木星 土星 天王星 海王星'.split(),'Mercury Venus Earth Mars Jupiter Saturn Uranus Neptune'.split()))
    需(len(set(星))==len(星)==2 and 项 in ('半径','公转周期'),'题目口径')
    半=项=='半径'
    列='Mean Radius' if 半 else 'Sidereal Orbital Period'
    c=tab[0].index(列)
    需(tab[1][c]==('(km)' if 半 else '(y)'),'单位')
    值={};格={};差={}
    for s in 星:
        row,=[r for r in tab[2:10] if r[0]==名[s]]
        m=re.fullmatch(r'([\d.]+) \[ D \] ±([\d.]+)' if 半 else r'([\d.]+) \[ B \]',row[c])
        需(m,'引用口径')
        格[s]=[row[0],row[c]]
        值[s]=D(m[1])*(1 if 半 else D('365.25'))
        if 半:差[s]=D(m[2])
    小,大=sorted(值,key=值.get)
    需(值[大]-值[小]>sum(差.values()),'区间不足以分辨')
    return dict(星球=星,指标=项,清单=定版,来源={k:v['网址'] for k,v in docs.items()},列=列,原格=格,
                算法='等体积球半径，千米取整' if 半 else '恒星周期，儒略年×365.25，天数取一位小数',
                数值={s:str(v) for s,v in 值.items()},展示={s:展示(v,'1' if 半 else '.1') for s,v in 值.items()},
                较大=大,较小=小,原比值=str(值[大]/值[小]),约倍数=展示(值[大]/值[小],'.01'),舍入='先用未舍入值计算长短或大小比，再四舍五入至两位小数，去尾零')
def 封存():
    题='金星和火星绕太阳一圈，哪颗用时更长？'
    星=['金星','火星']
    旧={}
    for 式 in ['自主选题/制作任务/*/选题.json','星球动画/制作任务/*/分镜核对.json','星球动画/技术验证/*/分镜核对.json','星球动画/测试数据/*.json','主题制作/记录/*.json']:
        for f in sorted(根.glob(式)):
            d=读(f);pair=d.get('星球') or (d['依据'].get('星球') if isinstance(d.get('依据'),dict) else None)
            if pair:
                需(set(pair)!=set(星),'已出现过此组合')
                旧[str(f.relative_to(根))]=pair
    需(len(旧)>=7 and all(not (根/x/'制作任务'/任务(题)).exists() for x in ['星球动画','自主选题']),'旧任务核对')
    d=本处/'预期封存'
    rec=dict(封存时间=时(),题面=题,任务=任务(题),已有样例和任务=旧,排除=['水星土星','木星火星','海王星水星'],预期=复算(星,'公转周期'),约定='只用原句，先预检再生产，成功再以同句复用。失败留证，禁止改题。')
    写(d/'盲题.json',rec)
    h=指(d/'盲题.json')
    写(d/'盲题.sha256',h+'  盲题.json')
    print('预封存',rec['封存时间'],len(旧),h)
if __name__=='__main__':封存()
