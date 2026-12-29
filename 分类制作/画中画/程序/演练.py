"""原创矢量式逐帧绘制。讲师和插入特写先编码为两个独立视频。"""
from 核权 import *
import wave
句=[
 ('同一根木杆，影子为什么会变长？','变长'),
 ('先把木杆竖直，地面保持水平。','竖直'),
 ('阳光从杆顶掠过，落在影子的末端。','末端'),
 ('正午太阳高，影子就短。','太阳高'),
 ('把光线放低，影子会沿着地面伸长。','放低'),
 ('看刻度，光线越斜，影子越长。','刻度'),
 ('所以，变化的是阳光的角度。','角度')]
def 讲师(t,声,绿):
    # 480×640 设计网格，双倍采样，以关节轴心算前臂和头部的运动。
    s=2
    im=Image.new('RGB',(480*s,640*s),'#00ff00' if 绿 else '#253356')
    d=ImageDraw.Draw(im)
    def 椭(x,y,r,h,c):d.ellipse(((x-r)*s,(y-h)*s,(x+r)*s,(y+h)*s),fill=c)
    def 多(ps,c):d.polygon([(int(x*s),int(y*s)) for x,y in ps],fill=c)
    def 线(ps,c,w):d.line([(int(x*s),int(y*s)) for x,y in ps],fill=c,width=round(w*s),joint='curve')
    def 弧(x,y,r,h,a,b,c,w):d.arc(((x-r)*s,(y-h)*s,(x+r)*s,(y+h)*s),a,b,fill=c,width=round(w*s))
    蓝='#233450';深='#111f34';白='#fff3da';橘='#ef703e';亮='#ff9255';耳='#984431';金='#ffd676'
    sway=math.sin(t*2.6)
    x=255+8*math.sin(t*1.32);y=261+6*sway+3*声
    # 尾巴、身体和两条有独立动作的手臂
    tx=405+22*math.sin(t*1.54)
    椭(tx,529,60,118,橘);多([(tx-58,504),(tx,365),(tx+57,500)],橘)
    多([(tx,364),(tx-32,443),(tx-11,432),(tx+2,449),(tx+15,430),(tx+32,445)],白)
    椭(250,580,151,180,深);椭(250,565,137,168,'#26527a')
    多([(136,450),(211,409),(293,409),(370,461),(354,641),(135,641)],'#26527a')
    椭(369,557,38,100,蓝)
    a=math.sin(t*2.8)+.35*math.sin(t*6)
    hand=(62+12*math.cos(t*1.5),409+28*a)
    线([(156,491),(104,559),hand],蓝,59)
    椭(104,555,30,35,蓝)
    线([(106,527),hand],'#397396',49)
    椭(*hand,32,41,深)
    线([hand,(hand[0]-24,hand[1]-62)],深,18)
    椭(hand[0]-24,hand[1]-62,9,9,深)
    椭(hand[0]+20,hand[1]-8,18,13,深)
    线([(306,538),(349,538)],金,4)
    椭(325,509,14,14,金);椭(325,509,6,6,蓝)
    for i in range(3):椭(248,521+43*i,5,5,'#9ac7d1')
    多([(167,426),(242,419),(310,416),(247,553)],'#f4d9af')
    多([(154,435),(207,489),(245,447),(294,489),(348,433),(301,405),(207,405)],白)
    多([(210,447),(247,460),(283,447),(283,488),(248,475),(210,488)],橘)
    椭(248,468,12,12,耳)
    # 三角耳与脸颊
    for z in [-1,1]:
        k=7*math.sin(t*3.4+z)
        多([(x+z*146,y-15),(x+z*(156+k),y-184),(x+z*39,y-91)],耳)
        多([(x+z*134,y-45),(x+z*(156+k),y-184),(x+z*32,y-103)],橘)
        多([(x+z*126,y-50),(x+z*(139+k),y-134),(x+z*72,y-81)],深)
        多([(x+z*120,y-60),(x+z*(132+k),y-108),(x+z*87,y-73)],'#f0a28c')
    椭(x,y+12,152,143,橘)
    多([(x-141,y-28),(x-184,y+46),(x-153,y+42),(x-176,y+71),(x-55,y+144),(x+55,y+144),(x+174,y+71),(x+147,y+42),(x+185,y+46),(x+137,y-30)],橘)
    多([(x-47,y-111),(x+13,y-149),(x+7,y-125),(x+51,y-135),(x+36,y-99)],橘)
    for z in [-1,1]:
        多([(x,y+102),(x+z*67,y+20),(x+z*177,y+44),(x+z*139,y+57),(x+z*167,y+71),(x+z*50,y+149),(x,y+161)],白)
        椭(x+z*58,y+71,58,47,白)
        椭(x+z*102,y+64,18,7,'#f4bda2')
        ex=x+z*65;ey=y+12
        椭(ex,ey,51,51,蓝);椭(ex,ey,44,44,'#ffcb87')
        blink=min(1,abs((t+.5)%3.17-1.58)*11)
        椭(ex-6,ey+2,10,1+18*blink,深)
        if blink>.6:椭(ex-8,ey-6,3,4,白)
        线([(ex-22,y-55-4*sway*z),(ex+14,y-61-5*sway*z)],深,7)
        弧(ex,ey,39,39,202,246,白,4)
    线([(x-20,y+5),(x+20,y+5)],深,8)
    椭(x-2,y+112,45,34,白)
    椭(x-3,y+109,21,3+13*声,深)
    if 声>.42:椭(x-3,y+110+7*声,12,5*声,'#f18975')
    椭(x-3,y+78,23,14,深);多([(x-24,y+82),(x-3,y+97),(x+18,y+82)],深)
    椭(x-10,y+73,6,3,'#7993a2')
    return im.resize((480,640),Image.Resampling.LANCZOS)
def 特写(u):
    im=Image.new('RGB',(1152,648),'#142b39');d=ImageDraw.Draw(im)
    for i in range(-10,34):d.line((i*48,0,i*48,648),fill='#203b49',width=1)
    for i in range(15):d.line((0,i*48,1152,i*48),fill='#203b49',width=1)
    def 椭(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    angle=65-40*(.5-.5*math.cos(u*math.pi))
    length=300/math.tan(math.radians(angle))
    end=226+length
    d.line((72,318,1070,318),fill='#698894',width=2)
    d.polygon([(226,280),(end,302),(end,334),(226,356)],fill='#071723')
    椭(end,318,16,'#071723')
    d.line((end,298,end,456),fill='#ed9252',width=3)
    椭(end,318,8,'#ffd27f')
    for i in range(26):
        x=226+i*30
        d.line((x,480,x,440 if i%5==0 else 462),fill='#f7ddaa' if x<=end else '#68889a',width=4 if i%5==0 else 2)
    d.line((226,480,976,480),fill='#9ab6be',width=2)
    for r,c in [(58,'#071723'),(51,'#b65336'),(41,'#ec7544'),(32,'#ffbb78'),(25,'#ed8551')]:椭(226,318,r,c)
    font=lambda n:ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',n)
    d.text((60,53),'俯视特写    /    影长与杆高之比',font=font(32),fill='#e9f0df')
    d.text((846,42),f'{length/300:.2f} ×',font=font(56),fill='#ffce75')
    for i in range(6):d.text((226+i*150,520),f'{i/2:g}',anchor='mm',font=font(25),fill='#e9f0df')
    return im
def 流写(p,n,size,draw,声音=None):
    cmd=ff+['-f','rawvideo','-pixel_format','rgb24','-s',size,'-r','24','-i','pipe:0']
    if 声音:cmd+=片源(声音)+['-c:a','aac','-b:a','160k']
    cmd+=['-vf','setsar=1,format=yuv420p','-threads','2','-c:v','libx264','-crf','13','-preset','veryfast','-movie_timescale','24000',p]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL) as proc:
        try:
            for f in range(n):proc.stdin.write(draw(f).tobytes())
            proc.stdin.close()
            需(proc.wait(timeout=30)==0,'视频编码失败')
        except BaseException:
            proc.kill();raise
def 准备(d,题,普通):
    c={'用途':私用,'最大帧数':上限}
    r=原.音频导演({'素材':{'发布':False},'脚本':{'句子':[{'口播':a,'字幕':a} for a,_ in 句]}},d,c)
    n=r['总帧'];镜=r['时码']
    导出字幕(镜,d/'讲解.srt')
    with wave.open(str(d/'旁白.wav')) as w:音=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float).reshape(n,2000)
    口=np.minimum(1,np.sqrt((音**2).mean(axis=1))/2850)
    口=np.convolve(口,[.18,.64,.18],mode='same')
    流写(d/'讲解.mp4',n,'480x640',lambda i:讲师(i/24,口[i],not 普通),d/'旁白.wav')
    k=镜[5]['帧数']
    流写(d/'补镜.mp4',k,'1152x648',lambda i:特写(i/(k-1)))
    files={'讲解':'讲解.mp4','补镜':'补镜.mp4','字幕':'讲解.srt'}
    kind='内部演练'
    auth={**授权项,'性质':kind,'主题':题,'授权方':'本项目内部原创图形与脚本','人物主体':'原创图形小狐老师（无真人）','声音主体':'Tingting 系统声音，仅本人私用评估','授权编号':'演练'+d.name,'生效日':str(datetime.date.today()),'截止日':str(datetime.date.today()+datetime.timedelta(days=30)),'文件指纹':{k:指纹(d/v) for k,v in files.items()}}
    写(d/'依据.json',auth)
    写(d/'清单.json',{'主题':题,'性质':kind,'文件':files,'授权凭证':'依据.json','凭证SHA256':指纹(d/'依据.json'),'重点':[k for _,k in 句],'补镜序号':6,'背景':'原背景' if 普通 else '绿幕','位置':'右','音轨':'主讲','增益分贝':{'主讲':-2,'旁白':-10}})
    return 核验(d,'清单.json',题,True)
