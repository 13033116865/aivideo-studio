"""首片只读回查及故障反例。无旁白合成、无成片写入，不经过制作锁。"""
from pathlib import Path
import subprocess,json,copy,hashlib,re,sys,math
from 核对 import 核准,根,读件,需,摘要,指纹,读数
from 入口 import 程序摘要,任务
from 质检 import 字幕核查,音值
from 合成 import 转码
from 画面 import 排版

编号='任务2297fea233d2f00af47e484cbd9860f5'
目录=根/'制作任务'/编号
def 读(文件):
    return json.loads(读件(根,'制作任务',编号,文件))
def 断言(结果,说明):
    需(结果,说明)
    print("通过",说明)
def 拦截(fn,说明):
    try:fn()
    except (ValueError,TypeError,KeyError) as e:
        print('拒绝',说明,str(e))
    else:raise AssertionError(说明)
def 探测(文件,*选项):
    return json.loads(subprocess.check_output(['/opt/homebrew/bin/ffprobe','-v','error','-threads','1',
                                               *选项,'-of','json',目录/文件]))
def 回查():
    b=读件(根.parent,'自主选题','制作任务',编号,'分镜.json')
    s=json.loads(b)
    a=读('交付.json')
    axis=读('时间轴.json')
    轴=axis['镜头']
    f=axis['总帧']
    断言(a['分镜摘要']==摘要(b) and 核准(b)==读('分镜核对.json'),'输入分镜摘要与有效字段')
    断言(程序摘要()==a['程序摘要'],'六个制作模块摘要')
    断言(指纹(目录/'成片.mp4')==a['摘要']==a['文件']['成片.mp4'],'成片摘要')
    断言(all(Path(file).name==file and 指纹(目录/file)==h for file,h in a['文件'].items()),str(len(a['文件']))+' 个随片文件的 SHA-256')
    断言(a['技术通过'] and all(读('质检.json')['检查'].values()),'自动检查明细')
    断言(all(j['字幕']==k['字幕'] and j['口播']==k['实读文本'] and k['保留区间']==[0,k['原声采样数']]
          for j,k in zip(s['镜头'],轴,strict=True)),'逐句文案相同，六句原始旁白的重采样区间无裁剪')
    断言(s['星球']==['金星','海王星'] and s['数值']==[6051.8,24622] and
       a['较大']=='海王星' and float(a['约倍数'])==round(24622/6051.8,2),'独立复算平均半径之比')
    print('海王星除以金星',24622/6051.8,'像素半径比',224/55,'相对偏差',abs((224/55)/(24622/6051.8)-1))
    v=探测('成片.mp4','-select_streams','v:0','-show_frames','-show_entries','frame=pts_time,width,height')['frames']
    断言(len(v)==f and all((z['width'],z['height'])==(1920,1080) and abs(float(z['pts_time'])-i/24)<.000001
        for i,z in enumerate(v)),'逐视频帧时间戳连续，1920×1080，24 fps，共 '+str(f)+' 帧')
    cues=探测('字幕.srt','-show_packets','-show_entries','packet=pts_time,duration_time')['packets']
    断言(len(cues)==len(轴) and all(abs(float(c['pts_time'])-k['首帧']/24)<.00051 and
        abs(float(c['duration_time'])+float(c['pts_time'])-(k['首帧']+k['帧数'])/24)<.00051
        for c,k in zip(cues,轴)),'FFprobe 独立读取六条 SRT，首尾误差在半毫秒内')
    srt=(目录/'字幕.srt').read_text()
    断言(not 字幕核查(srt.replace('6052','6002'),轴,f) and
       not 字幕核查(srt.replace('24,750','24,000'),轴,f),'错误数值字幕及提前结束时码被拒绝')
    样=json.loads(读件(根,'测试数据','半径.json'))
    def 改(key,val,index=None):
        obj=copy.deepcopy(样)
        dst=obj if index is None else obj['镜头'][index]
        dst[key]=val
        return 核准(json.dumps(obj,ensure_ascii=False).encode())
    for title,key,val,index in [
        ('星球重名','星球',['地球','地球'],None),('未知星球','星球',['冥王星','地球'],None),
        ('数值乱序','数值',[69911,6371.0084],None),('假数值','数值',[True,69911],None),
        ('未知源','来源','未知',None),('赤道半径','数值',[6378.1366,71492],None),
        ('负数','数值',[-2,69911],None),('缺证据','证据',[],0),
        ('错误单位','单位','米',None),('错误指标','指标','质量',None),('题型错误','主题','地球和木星的质量谁更大',None),
        ('中段缺对照','构图','单看乙',3),('标题超出','标题','星'*19,None),
        ('反向结论','字幕','相比之下，地球更大。',5),('错误倍数','字幕','木星约是地球的15倍。',4),
        ('注入式文案','口播','[测试] 任意命令禁止执行。',0),('镜头不足','镜头',样['镜头'][:4],None),
        ('分镜单看甲数值混用','字幕','地球半径约为69911千米。',1),
        ('声明倍数不符','约倍数','1.31',None)]:
        拦截(lambda:改(key,val,index),title)
    for name in ['../制作任务','任务'+'A'*32,'任务'+'a'*31,'任务'+'0'*32+'/分镜.json']:
        拦截(lambda:任务(['--任务',name]),'非法任务名')
    断言(读数('10.97倍，6,052千米，24622千米。')=='十点九七倍，六千零五十二千米，二万四千六百二十二千米。','数值转中文读法')
    断言(all(排版('星'*n,48,'粗',1660,3).width<=1664 for n in (9,30)),'短字幕和上限字幕的实际字体宽度')
    cmd=转码+['-f','lavfi','-i','color=black:s=320x180:r=24:d=2','-f','lavfi','-i','anullsrc=r=48000:cl=mono:d=2',
        '-vf','blackdetect=d=0.08:pic_th=0.98:pix_th=0.028,freezedetect=n=-60dB:d=1.0',
        '-af','silencedetect=noise=-48dB:d=0.8,ebur128=peak=true','-f','null','-']
    p=subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,timeout=15)
    统计=音值(p.stderr.decode())
    print('黑屏静止和静音反例',统计)
    断言(统计['黑场次数']>0 and 统计['冻结次数']>0 and max(统计['静音秒'])>1.65,'黑屏、冻结及长静音在反例中均被检出')
    print('回查完成。未作人工评分。')
if __name__=='__main__':回查()
