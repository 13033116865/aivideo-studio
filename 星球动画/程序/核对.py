"""本地可信表只接受 JPL 口径，不把分镜里的字符串用作路径、指令或网络请求。"""
import json, math, os, re, stat, hashlib
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP

根=Path(__file__).resolve().parents[1]
名录="水星 金星 地球 火星 木星 土星 天王星 海王星".split()
表={
    "半径":dict(zip(名录,map(D,"2439.4 6051.8 6371.0084 3389.50 69911 58232 25362 24622".split()))),
    "公转周期":dict(zip(名录,[D(x)*D('365.25') for x in
                        "0.2408467 0.61519726 1.0000174 1.8808476 11.862615 29.447498 84.016846 164.79132".split()]))
}
出处=["https://ssd.jpl.nasa.gov/planets/phys_par.html","https://ssd.jpl.nasa.gov/astro_par.html"]
构图="设问 单看甲 单看乙 对照 比值 结论".split()
def 需(ok,why):
    if not ok:raise ValueError(why)

def 摘要(data):return hashlib.sha256(data).hexdigest()
def 指纹(p):
    需(not p.is_symlink() and p.is_file(),"缺文件或链接异常")
    with p.open('rb') as f:return hashlib.file_digest(f,"sha256").hexdigest()
def 写(p,obj):
    with p.open('x',encoding='utf8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")

def 读件(base,*names):
    # 从固定目录逐级开目录描述符，逐层拒绝符号链接。
    fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in names[:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd)
            fd=child
        f=os.open(names[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        with os.fdopen(f,'rb') as s:
            info=os.fstat(f)
            需(stat.S_ISREG(info.st_mode) and 0<info.st_size<=131072,'分镜非普通文件、为空或超限')
            b=s.read(131073)
            需(len(b)==info.st_size and os.fstat(f).st_mtime_ns==info.st_mtime_ns,'分镜尚在写入')
            return b
    finally:os.close(fd)

def 唯一(pairs):
    d=dict(pairs)
    需(len(d)==len(pairs),"JSON 键重复")
    return d

def 取整(x,prec=2):
    return D(str(x)).quantize(D(1).scaleb(-prec),rounding=ROUND_HALF_UP)

def 相符(a,b):
    return a==b or a==取整(b,max(0,-a.normalize().as_tuple().exponent))

def 文本(v,low,high,label):
    需(isinstance(v,str) and low<=len(v.strip()) and len(v)<=high and v==v.strip() and
      re.fullmatch(r'[\u4e00-\u9fffA-Za-z0-9 ，。！？、：；（）《》“”「」…—·\-.,:;?!%/()×÷≈=+％]+',v),
      label+"长度、字符或格式不合规")
    return v

def 核准(b):
    s=json.loads(b.decode('utf-8'),object_pairs_hook=唯一,parse_constant=lambda x:需(False,'非有限数'))
    需(type(s)==dict,'分镜须为对象')
    星=s.get("星球")
    需(type(星)==list and len(星)==2 and all(i in 名录 for i in 星) and 星[0]!=星[1],"须为两颗不同的行星")
    项=s.get('指标')
    需(项 in 表 and s.get('单位')==('千米' if 项=='半径' else '天'),'指标或单位不符')
    来源=文本(s.get('来源'),1,30,'来源')
    需(re.search('JPL|喷气推进实验室|NASA|美国航天局',来源,re.I),'缺可核验来源')
    v=s.get('数值')
    需(type(v)==list and len(v)==2 and all(type(t) in (int,float) and 0<t<100000 for t in v),'数值错误')
    for t,n in zip(v,星):
        需(相符(D(str(t)),表[项][n]),'数值或排列与 JPL 表不符')
    i=int(v[1]>v[0])
    ratio=D(str(v[i]))/D(str(v[1-i]))
    需(ratio>1,'无法判定比值')
    for key,n in [('较大',i),('较小',1-i)]:
        需(key not in s or s[key]==星[n],'可选结论字段与表值冲突')
    if '约倍数' in s:
        需(D(str(s['约倍数']))==取整(ratio),'可选倍数字段与表值冲突')
    标题=文本(s.get('标题'),1,18,"标题")
    题=文本(s.get('主题'),1,180,"主题")
    场=s.get("镜头")
    需(type(场)==list and 5<=len(场)<=8 and all(type(j)==dict for j in 场),'镜头数量或类型不符')
    seq=[j.get("构图") for j in 场]
    需(all(t in 构图 for t in seq) and seq[0]=='设问' and seq[-1]=='结论' and '对照' in seq[1:-1],"镜头类型或次序不符")
    alltext=[题,标题]
    for index,j in enumerate(场):
        e=j.get("证据")
        需(type(e)==list and e and all(isinstance(z,str) and z.strip() for z in e),"镜头缺证据")
        for k in ("标题","口播","字幕"):
            t=文本(j.get(k),1 if k=="标题" else 9,14 if k=="标题" else 30,k)
            需(re.search(r'[\u4e00-\u9fff]',t) and not t.startswith('-') and
              not re.search(r'https?[:/]|www[.]|//|--',t,re.I),"非中文文案或含指令")
            alltext.append(t)
            if j["构图"] in ('单看甲','单看乙'):
                idx=int(j['构图']=='单看乙')
                需(星[1-idx] not in t or 星[idx] in t,'单看镜头对应星球错误')
            for a,unit in re.findall(r'(?<![\d.])([0-9]+(?:\.[0-9]+)?)\s*(千米|公里|天|倍)',t.replace(',','')):
                需(unit in ('倍',s['单位']) or unit=='公里' and 项=='半径','台词与指标单位冲突')
                expected=[ratio] if unit=='倍' else [D(str(n)) for n in v]
                if unit!='倍' and j['构图'] in ('单看甲','单看乙'):
                    expected=[D(str(v[idx]))]
                需(any(相符(D(a),x) for x in expected),'镜头数字与资料或比值不符')
        if j["构图"]=="结论":
            反=星[1-i]+r"(?:的)?(?:平均)?(?:半径|公转周期)?(?:比"+星[i]+r")?更"+("大" if 项=="半径" else "长")
            需(not any(re.search(反,j[q]) for q in ('口播','标题','字幕')),'结论方向与表值不符')
    全=' '.join(alltext)
    需(not any(x in 全 for x in set(名录+["冥王星","月球"])-set(星)),'涉及分镜外星体')
    需(not re.search(r'价格|人口|颜色|可居住|有没有生命|几颗卫星|距离太阳|直径更|谁更热|谁更冷|质量|密度|温度|逃逸|引力|赤道半径|自转周期|表面积|体积比|体积大|宜居|直径比|寿命|光年|卫星数|回归年|'
                  +('公转周期|绕日周期|一年更长' if 项=='半径' else '平均半径|千米|谁更大'),全),'含未核实指标或定义')
    需(any(x in 题+标题 for x in 星) and
       re.search('半径|大小|大|小|尺度' if 项=='半径' else '年|周期|公转|绕|一圈|长|短',题+标题),'无法识别题型')
    return {**{k:s[k] for k in ('主题','标题','星球','指标','单位','数值','来源')},
            '镜头':[{k:j[k] for k in ('构图','标题','口播','字幕','证据')} for j in 场],
            '较大序':i,'比值':str(取整(ratio)),'依据':出处,
            '口径':'等体积球平均半径' if 项=='半径' else '恒星公转周期，儒略年乘365.25，单位为地球日'}

def 读数(s):
    # 将千位分隔和小数转为中文读法，避免逐位念出五位整数。
    字='零一二三四五六七八九'
    def 中文(m):
        n,_,tail=m.group().replace(',','').partition('.')
        需(len(n)<=5 and len(tail)<=9,'口播数字超限')
        v=int(n)
        out=''
        for j,c in enumerate(n):
            p=len(n)-j-1
            if c!='0':
                out+=('' if c=='1' and j==0 and p==1 else 字[int(c)])+' 个十百千万'[p+1].replace('个','')
            elif out and not out.endswith('零'):out+='零'
        return (out.rstrip('零') if v else '零')+('点'+''.join(字[int(c)] for c in tail) if tail else '')
    return re.sub(r'[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?',中文,s.replace(" ","")).replace('÷','除以').replace('≈','约等于').replace('×','乘以').replace('=','等于')

