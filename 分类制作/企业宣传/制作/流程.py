"""仅在本进程绑定企业处理器。稳定库负责建图、交接、失败留档与恢复。"""
import argparse,contextlib,types
from unittest.mock import patch
from 画版 import *
from 声音 import 对齐
from 验片 import 核片

def 版本明细(研究):
    n=稳定/'制作引擎/node_modules'
    源=[根/'运行.command']+[p for p in sorted(程序.rglob('*')) if p.is_file()]
    return {"修订":"企业宣传一版","稳定库摘要":原.版本(),"源文件":{str(p.relative_to(根)):指纹(正规(p)) for p in 源},
        "核权资料摘要":摘要(研究),"系统":os.uname().release,"Python":sys.version.split()[0],
        "工具":{k:包版本(k) for k in ('langgraph','langgraph-checkpoint-sqlite','numpy','Pillow')},
        "字体摘要":指纹(Path('/System/Library/Fonts/Hiragino Sans GB.ttc')),
        "Remotion":json.loads((n/'remotion/package.json').read_text())['version'],
        "Node":执行(['node','--version']).decode().strip(),"FFmpeg":执行(['ffmpeg','-version']).decode().splitlines()[0],
        "ffprobe":执行(['ffprobe','-version']).decode().splitlines()[0],
        "浏览器":指纹(n/'.remotion/chrome-headless-shell/158.0.8127.2-remotion-v3/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell')}

def 稿(b):
    句=b["分镜"]+[片尾(b['品牌'])]
    return {"品牌":b["品牌"],"句子":[{**m,"字幕":m["文案"],"口播":m["文案"]} for m in 句],"混音":b["混音"]}

def 授权(c):
    需(c["用途"]==私用 and not any(c.get(k) for k in ('联网','费用上限元','发布','外部素材')),'授权越界')

def 视频剪辑师(s,d,c):
    授权(c)
    包=s['研究']['包']
    轴=编排(包,s['旁白'])
    需(s['动画']['镜头']==稿(包)['句子'] and s['动画']['素材']==s['素材']['图形'] and not s['素材']['发布'],'未许可素材或脚本变动')
    总=轴['总帧'];需(总<=c['最大帧数'],'帧数超限')
    源=c['取件']("素材","纹理")
    需({p.name:指纹(正规(p)) for p in 源.iterdir()}==s['素材']['图形'],'图形摘要变动')
    轴['纹理']=s['素材']['图形']
    写(d/'时间轴.json',轴);写(d/'字幕.json',字幕表(轴))
    (d/'字幕.srt').write_text(字幕串(轴))
    执行(['node',程序/'渲染.cjs',d/'时间轴.json',源,d,'正式'],程序,超时=420,日志=d/'渲染.log')
    旁=c['取件']("旁白","旁白.wav")
    执行(["ffmpeg","-nostdin","-hide_banner","-nostats","-n","-i",d/"画面.mp4","-i",旁,
         "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","160k",
         "-af",f"loudnorm=I=-17:TP=-1.8:LRA=9,aresample=48000,apad=whole_len={总*2000},atrim=end_sample={总*2000},asetpts=N/SR/TB","-ar","48000",
         "-metadata","title="+包["主题"]+" · "+包["性质"]+" · 禁止外发","-movflags","+faststart",d/"成片.mp4"],超时=100,日志=d/'合流.log')
    return {"总帧":总,"帧率":24,"帧宽":1920,"帧高":1080,"时间轴":读(d/'时间轴.json'),"文件":"成片.mp4","音乐":None,"范围":私用,"发布":False,"费用":0,
            "字幕":读(d/'字幕.json'),"时码文件":(d/'字幕.srt').read_text(),"纹理摘要":摘要(轴['纹理']),"成片摘要":指纹(d/"成片.mp4")}

def 制作(a,研究):
    包=研究["包"];演练=包['性质']=='内部演练'
    环=版本明细(研究);版=摘要(环)
    依据={'版本':版,'演练':演练,'清单':研究['清单'],'登记摘要':研究['登记摘要'],'清单摘要':研究["核准"]["清单摘要"]}
    if a.恢复:
        需(读(输出/a.恢复/'依据.json')==依据,'版本或授权发生变化，请新建任务')
        需(读(输出/a.恢复/'任务.json')['版本']==版,'恢复版本不符')
    def 总导演(s,d,c):
        授权(c)
        需(研究['原题']==c['主题'] and c["版本"]==版 and c["最大帧数"]==a.限帧,'原始任务不匹配')
        写(d.parent/'依据.json',依据);写(d/'版本.json',环)
        return {"主题":c['主题'],"类型":"企业宣传","用途":私用,"性质":包["性质"],"清单":研究["清单"],"核权资料摘要":摘要(研究)}
    def 研究员(s,d,c):
        需(s['选题']['核权资料摘要']==摘要(研究),'输入摘要变更')
        return 研究
    def 编剧(s,d,c):
        需(s["研究"]==研究,'品牌资料冲突')
        return 稿(包)
    def 分镜导演(s,d,c):
        需(s['脚本']==稿(包),'脚本与原文不同')
        return {"镜头":s['脚本']['句子'],"品牌":包["品牌"],"性质":包["性质"]}
    def 视觉设计师(s,d,c):
        for m in s['分镜']['镜头']:字带(m['文案'])
        return {"品牌":包["品牌"],"字幕区":[152,922,1616,88],"落版区":[340,160,1240,576],"画幅":[1920,1080],"帧率":24}
    def 素材管理(s,d,c):
        授权(c)
        需(s['分镜']['镜头']==稿(包)['句子'],'分镜非核准版')
        # 渲染前静态字卡只依赖原文字形，实测语长稍后合入。
        轴={"文件":[f"画面{i}"+Path(g["文件"]).suffix.lower() for i,g in enumerate(包['素材'])],
           "镜头":[{**m,'序':i} for i,m in enumerate(s['分镜']['镜头'])]}
        图=制图(包,轴,d/'纹理')
        return {"图形":图,"发布":False,"外发":False,"音乐":None,"性质":包["性质"],"依据":研究["核准"],"来源":包['素材']}
    def 动画设计师(s,d,c):
        需(s['视觉']['品牌']==包['品牌'] and s['素材']['来源']==包['素材'],'图形和颜色不一致')
        return {"镜头":s["分镜"]["镜头"],"素材":s["素材"]["图形"],"周期帧":96,"振幅像素":28}
    def 质量评估师(s,d,c):
        # 重新核权，防止运行中输入被替换。
        复读=选择(研究['原题'],研究['清单'],演练)
        需(复读==研究,'制作期间素材改变')
        return 核片(s,d,c,复读)
    def 复盘(s,d,c):
        q=s['质检']
        return {"通过":q["通过"],"待修":[k for k,v in q['检查'].items() if not v],"用途":私用,"发布":False,"人工评分":None,
                "候选经验":"逐帧核对尾版文字和标志。产品交互页逐时刻采样，避免文字和日轮交叉淡化时出现双影。","更改共享配置":False}
    加载原协议=原.加载
    def 协议():
        t=加载原协议()
        for 角,v in t.items():
            v['description']='企业宣传离线评估，复用稳定版输入输出约定'
            v['tools']='企业专用处理器 '+角+' · 只读核权清单与本机工具'
            v['revision']='企业宣传一版'
        return t
    需(shutil.disk_usage(根).free>3*1024**3,'剩余空间不足三 GiB')
    需(sum(p.stat().st_size for p in 输出.rglob('*') if p.is_file())<3*1024**3,'交付区已达三 GiB，停止新增')
    角色=types.SimpleNamespace(总导演=总导演,研究员=研究员,编剧=编剧,分镜导演=分镜导演,视觉设计师=视觉设计师,素材管理=素材管理,
                           动画设计师=动画设计师,音频导演=对齐,视频剪辑师=视频剪辑师)
    参数=argparse.Namespace(主题=a.主题,恢复=a.恢复,帧数=None if a.恢复 else a.限帧,步数=None,重试=None,用途=None,
                        中断=None,短暂失败=None,提交后中断='视频剪辑师' if a.演练中断 else None)
    with patch.multiple(原,产出=输出,生产=角色,版本=lambda:版,加载=协议,质量评估师=质量评估师,复盘=复盘):
        原.运行(参数)
