"""按原始授权数据重建字面参照，逐帧检查采用同一套独立栅格。"""
from 核权 import *
def 置字(im,文,宽,字号,中,色,间=0):
    字=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',字号,index=2)
    画=ImageDraw.Draw(im)
    宽度=sum(字.getlength(c) for c in 文)+(len(文)-1)*间
    需(宽度<=宽,'字形越界')
    左=round(中[0]-宽度/2)
    for c in 文:
        画.text((左,中[1]),c,fill=色,font=字,anchor='lm')
        左+=字.getlength(c)+间

def 字带(文):
    im=Image.new('RGB',(1616,88),'#10262d')
    置字(im,文,1520,52,(808,44),'#fffaf0',2)
    return im

def 落版(品牌,标志):
    需(指纹(标志)==品牌["标志摘要"],'标志原件无效')
    im=Image.new('RGB',(1240,576),品牌['纸色'])
    with Image.open(标志) as q:
        logo=ImageOps.contain(q.convert('RGBA'),(216,216),Image.Resampling.LANCZOS)
        im.paste(logo,(620-logo.width//2,133-logo.height//2),logo)
    标区=np.asarray(im)[:246,505:735].astype(float)
    需(标区.std(axis=(0,1)).max()>12,'标志在品牌底色上不可见')
    置字(im,品牌['名称'],1140,119,(620,333),品牌['主色'],14)
    置字(im,品牌['宣传语'],1140,52,(620,485),品牌['主色'],5)
    return im

def 校轴(轴,包):
    稿=包["分镜"]+[片尾(包['品牌'])]
    需(len(轴['镜头'])==len(稿) and 轴["品牌"]==包["品牌"] and 轴["性质"]==包["性质"],'镜头数量、模式或品牌不符')
    累=0
    for i,(m,文) in enumerate(zip(轴['镜头'],稿,strict=True)):
        需(all(m[k]==v for k,v in 文.items()) and m['字幕']['text']==m['文案']==m['口播'],'脚本与核准原文脱节')
        需(m['序']==i and m['首帧']==累 and m['帧数']>=36 and m['帧数']%6==0,'时间轴断裂或节拍错误')
        累+=m['帧数']
        需(m['字幕']['startMs']==round(m['首帧']*1000/24) and m['字幕']['endMs']==round(累*1000/24),'字幕时码冲突')
    需(累==轴['总帧']<=1200,'总帧不符')
    核尾(轴['镜头'][-1],包['品牌'],根/包['素材'][0]['文件'])

def 字幕表(轴):
    return [m['字幕'] for m in 轴['镜头']]

def 字幕串(轴):
    return '\n\n'.join(f"{i+1}\n{时间(z['startMs'])} --> {时间(z['endMs'])}\n{z['text']}" for i,z in enumerate(字幕表(轴)))+'\n'

def 编排(包,声):
    镜=[{**m,**c} for m,c in zip(包['分镜']+[片尾(包['品牌'])],声['时码'],strict=True)]
    轴={"品牌":包['品牌'],"性质":包["性质"],"总帧":声['总帧'],"镜头":镜,"帧率":24,
       "文件":[f"画面{i}"+Path(g["文件"]).suffix.lower() for i,g in enumerate(包['素材'])],
       "层":["原图与实录","弧线与景深","品牌标志和原文","逐帧字幕","旁白","原创转场提示音"]}
    校轴(轴,包)
    return 轴

def 制图(包,轴,src):
    需([m["文案"] for m in 轴["镜头"]]==[m["文案"] for m in 包["分镜"]+[片尾(包["品牌"])]],"待排字原文不合规")
    src.mkdir()
    for 名,g in zip(轴['文件'],包['素材'],strict=True):
        p=本地(g['文件'],{'.jpg','.jpeg','.png'})
        shutil.copyfile(p,src/名)
        需(指纹(src/名)==g['摘要'],'取图后摘要不同')
    落版(包['品牌'],src/轴['文件'][0]).save(src/'落版.png')
    for m in 轴['镜头']:字带(m['文案']).save(src/f"字带{m['序']}.png")
    return {f.name:指纹(f) for f in src.iterdir()}
