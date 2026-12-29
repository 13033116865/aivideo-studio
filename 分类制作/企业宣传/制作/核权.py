"""清单只选择已登记的画面，不能靠自己的字段给自己授权。"""
import json, os, re, sys, hashlib, shutil, unicodedata
from pathlib import Path
from importlib.metadata import version as 包版本
from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np

程序=Path(__file__).resolve().parent
根=程序.parent
稳定=根.parents[1]/"代码库"
输出=根/"交付"
登记=根/"素材/核权登记.json"
内置="素材/内部原作/清单.json"
sys.path.insert(0,str(稳定))
import 工作室 as 原
import 生产角色 as 旧
import 成片检查 as 检
from 工作室 import 指纹,摘要,私用
from 生产角色 import 写,执行,时间

def 需(x,原因):
    if not x: raise ValueError(原因)

def 正规(f,界=根):
    return 原.安全(f,界)

def 本地(n,后缀):
    需(type(n)==str and 0<len(n)<=150 and n.startswith('素材/') and '\\' not in n and ':' not in n
       and all(p not in ('','.','..') for p in n.split('/')) and not any(ord(x)<32 for x in n),'只收素材目录中无跳转的相对路径')
    f=正规(根/n,根/"素材")
    需(f.is_file() and f.suffix.lower() in 后缀 and f.stat().st_size<=8*1024**2,"文件缺失、类型或大小不合规")
    return f

def 读(p):
    正规(p)
    需(p.is_file() and p.stat().st_size<=512*1024,"缺失或过大的结构文件")
    def 唯一(pairs):
        需(len(dict(pairs))==len(pairs),'重复字段')
        return dict(pairs)
    def 拒(x):raise ValueError('非法数字')
    return json.loads(p.read_text(encoding='utf8'),object_pairs_hook=唯一,parse_constant=拒)

def 键(d,n):
    需(type(d)==dict and set(d)==set(n.split()),'字段不完整或含未许可字段 '+n)

def 文字(v,n):
    需(type(v)==str and 1<=len(v)<=n and v.strip()==v and re.fullmatch(r'[\u4e00-\u9fa5A-Za-z0-9 ，。！？、·《》：\-]+',v)
       and re.search('[一-龥]',v),'中文文案、字符或长度不合规')
    需(not re.search('全网第一|世界第一|唯一指定|百分之百|保证收益|销量第一|全国首创',v),'缺少宣传主张授权')

def 看图(p,用途):
    with Image.open(p) as im:
        w,h=im.size
        需(im.format==('PNG' if p.suffix.lower()=='.png' else 'JPEG') and 96<=min(w,h) and max(w,h)<=4096 and w*h<=9000000
           and getattr(im,'n_frames',1)==1 and im.getexif().get(274,1)==1,'不是合规静态图片')
        if 用途=='品牌标志':
            需(im.format=='PNG' and .5<=w/h<=2,'标志须为比例合规的 PNG')
            底=Image.new('RGB',im.size,'#f6f1df');底.paste(im,(0,0),im.convert('RGBA').getchannel('A'))
        else:
            需(w>=960 and h>=540 and 1.45<=w/h<=1.95 and im.convert("RGBA").getchannel("A").getextrema()==(255,255),'场景须为不透明的横版产品图')
            底=im.convert('RGB')
        需(np.asarray(底.resize((96,64))).astype(float).std(axis=(0,1)).max()>9,'空白标志或场景')
    return [w,h]

def 片尾(品牌):
    return {"类型":"落版","标题":品牌["名称"],"文案":品牌["名称"]+"，"+品牌["宣传语"],
            "取图":[0],"运动":"回环","原文":品牌["宣传语"],"标志摘要":品牌["标志摘要"]}

def 核尾(镜,品牌,标志):
    需(all(镜.get(k)==v for k,v in 片尾(品牌).items()) and 指纹(标志)==品牌["标志摘要"],"片尾标志、品牌名称或宣传语原文不符")

def 验包(b,a):
    键(b,"版本 性质 范围 主题 品牌 素材 分镜 混音 依据")
    需(type(b["版本"])==int and b["版本"]==1 and b["范围"]==a["范围"]==私用 and b["性质"]==a["性质"]
       and b["依据"]==a["依据"] and a["依据"].strip() and a["说明"].strip(),'授权范围或依据不符')
    文字(b["主题"],36)
    v=b["品牌"];键(v,'名称 宣传语 主色 点色 纸色 标志摘要')
    需(v==a["品牌"],'核准品牌、名称或宣传语不符')
    文字(v['名称'],7); 文字(v['宣传语'],18)
    需(v["名称"] in b["主题"],"主题与品牌不匹配")
    for k in ("主色","点色","纸色"):
        需(re.fullmatch('#[a-fA-F0-9]{6}',v[k]),'颜色格式异常')
    def 亮(x):return sum(w*(max(0,(int(x[i:i+2],16)/255+.055)/1.055)**2.4) for w,i in zip((.2126,.7152,.0722),(1,3,5)))
    需((亮(v['纸色'])+.05)/(亮(v["主色"])+.05)>7,'品牌底色对比度不够')
    图=b['素材'];需(type(图)==list and 3<=len(图)<=36,'缺少产品、标志或素材数量超限')
    大小=0;已见=set();尺寸=[]
    for i,g in enumerate(图):
        键(g,'文件 用途 摘要 来源 范围')
        需(g['范围']==私用 and type(g['来源'])==str and 5<=len(g['来源'].strip())<=140,'无素材授权或来源')
        需(g['用途'] in (['品牌标志'] if i==0 else ['产品画面','操作画面']),'用途不符')
        p=本地(g['文件'],{'.png','.jpg','.jpeg'})
        大小+=p.stat().st_size; 需(大小<56*1024**2,"素材总量超限")
        需(指纹(p)==g['摘要'] and g['摘要'] not in 已见,"文件摘要不符或重复")
        已见.add(g['摘要']);尺寸.append(看图(p,g['用途']))
    核尾(片尾(v),v,根/图[0]["文件"])
    镜=b['分镜'];需(type(镜)==list and 3<=len(镜)<=7,"分镜数越界")
    使用={0};总字=0
    for x in 镜:
        键(x,'类型 标题 文案 取图 运动')
        t=x['类型'];ids=x['取图']
        需(t in 规则 and x['运动'] in 规则[t][0],'未核准的运动或镜头')
        文字(x['标题'],9);文字(x['文案'],26);总字+=len(x['文案'])
        需(type(ids)==list and 规则[t][1]<=len(ids)<=规则[t][2] and all(type(i)==int and 0<i<len(图) for i in ids)
           and len(set(ids))==len(ids),"取图数量、编号或重复异常")
        需(all(图[i]['用途']==('操作画面' if t=='操作' else '产品画面') or t=='全景' for i in ids),'取图用途不符')
        if t=='操作':需(len({tuple(尺寸[i]) for i in ids})==1,'操作序列大小不一致')
        使用.update(ids)
    需(使用==set(range(len(图))) and 总字<=146 and 镜[0]['类型']=='开场' and any(t['类型'] in ('特写','展陈') for t in 镜),'无产品场景、有未使用素材或文案超限')
    文字(片尾(v)['文案'],26)
    轨=b['混音'];键(轨,'旁白 提示音')
    需(all(type(r) in (float,int) for r in 轨.values()) and .55<=轨['旁白']<=1 and 0<=轨['提示音']<=.7,'混音超限')
    return 尺寸

规则={"开场":(["推近","拉远"],1,1),"全景":(["拉远","推近"],1,1),"操作":(["跟随"],2,30),"特写":(["横移","推近"],1,1),"展陈":(["展开"],3,3)}

def 选择(题,n,演):
    if not n and not 演:
        raise PermissionError("缺料，未制作。需本地核权登记、品牌名称与宣传语原文、标志、至少两张产品或操作画面、逐项来源用途与文件摘要、核准分镜。请指定 --清单，内部虚构样片须显式 --演练。")
    n=n or 内置
    p=本地(n,{'.json'})
    表=读(登记); 需(n in 表,"清单未登记核权")
    a=表[n]
    需(a["性质"]==("内部演练" if 演 else "授权评估") and (演 or not n.startswith("素材/内部原作/")),"内部素材必须显式 --演练，模式不可混用")
    需(指纹(p)==a["清单摘要"],"清单摘要与核准登记不符")
    需(type(a["证明"])==list and 1<=len(a["证明"])<=4,"缺少核权证明")
    for 证 in a["证明"]:
        q=本地(证["文件"],{".txt",".md",".json",".html",".pdf"})
        需(q.stat().st_size>20 and 指纹(q)==证['摘要'],"授权证明已变动或缺失")
    b=读(p)
    题式=re.sub(r'[ ·　\-]','',题) if isinstance(题,str) else ''
    名=b['品牌']['名称']
    题名=re.sub(r'[ ·　\-]','',b['主题'])
    题集={前+中+后 for 前 in ('','企业宣传','企业宣传片') for 中 in (题名,名) for 后 in ('','企业宣传','企业宣传片','内部演练' if 演 else '')}
    if 演:题集.update(['企业宣传','企业宣传片','企业宣传内部演练','企业宣传片内部演练'])
    需(题式 in 题集 and len(题)<=72 and not re.search(r'[\x00-\x1f]',题),"主题与核准品牌不符，内部演练请用「弧汐光影海报台」")
    尺寸=验包(b,a)
    return {"包":b,"清单":n,"核准":a,"尺寸":尺寸,"登记摘要":指纹(登记),"原题":题}
