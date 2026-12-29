from 基础 import *
from urllib.parse import urlencode,parse_qsl
import html
from PIL import Image,ImageStat

def 参数实验(关键词):
    需(发行版本("requests")=="2.34.2","演示版本未核准")
    需(re.fullmatch("[A-Za-z]{1,7} [A-Za-z]{1,7}",关键词),"只允许双词演示")
    结果=执行([sys.executable,"-B",程序/"演示.py",关键词],超时=15).decode().splitlines()
    查询=urlencode([("q",关键词),("page",2)])
    需(结果==["PreparedRequest","GET /find?"+查询] and parse_qsl(查询)==[("q",关键词),("page","2")],"实际输出与独立复算不符")
    return {"输入":关键词,"版本":发行版本("requests"),"项目":"psf/requests","查询":查询,"终端":结果,
        "命令":'python3 -B 演示.py "'+关键词+'"',"脚本指纹":指纹(程序/"演示.py"),"已发送":False}

def 实测截图(实验,目录):
    需({k:v for k,v in 实验.items() if k!="多值结果"}==参数实验(实验["输入"]),"实验记录与重跑不符")
    页面=目录/"本地实验.html"
    样式="body{background:#0d2027;color:#d5e9d9;margin:0;padding:48px 54px;font:42px/1.65 Menlo}header{color:#94cdb7;font:29px Menlo;letter-spacing:3px}pre{margin:24px 0 0;font:inherit}b{color:#cff471;font-weight:500}"
    页面.write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \x27none\x27;style-src \x27unsafe-inline\x27"><style>'+样式+'</style><header>REQUESTS  /  '+实验["版本"]+'    +    LOCAL RUN</header><pre>$ '+html.escape(实验["命令"])+'\n<b>'+html.escape("\n".join(实验["终端"]))+'</b></pre>')
    p=目录/"本地实验.png"
    执行(["node",程序/"画面/实拍.cjs",浏览器,目录],超时=25,日志=目录/"截图过程.log")
    with Image.open(p) as im:需(im.size==(1210,380) and ImageStat.Stat(im.convert("L")).stddev[0]>12,"本地实验页截图为空")
    return 指纹(p)

def 日照(纬度,赤纬):
    a,b=map(math.radians,(纬度,赤纬))
    半昼=math.acos(max(-1,min(1,-math.tan(a)*math.tan(b))))
    return {"高度":round(90-abs(纬度-赤纬),1),"昼长":round(24*半昼/math.pi,2)}

def 半球实验(纬,倾):
    需(type(纬)==int and 25<=纬<=55 and 23.3<=倾<=23.6,"纬度或轴倾角超出限定")
    表=[{"节气":名,"赤纬":角,"北":日照(纬,角),"南":日照(-纬,角)} for 名,角 in [("六月至日",倾),("二分日",0),("十二月至日",-倾)]]
    六,分,冬=表
    需(六["北"]==冬["南"] and 六["南"]==冬["北"] and 六["北"]["昼长"]>12>六["南"]["昼长"] and 分["北"]["昼长"]==分["南"]["昼长"]==12,"半球对称性错误")
    for 行 in 表:
        for 名,度 in [("北",纬),("南",-纬)]:
            a,b=map(math.radians,(度,行["赤纬"]))
            光=[math.sin(a)*math.sin(b)+math.cos(a)*math.cos(b)*math.cos((i+.5)*math.pi/720) for i in range(1440)]
            需(abs(sum(v>0 for v in 光)/60-行[名]["昼长"])<.025 and abs(math.degrees(math.asin(max(光)))-行[名]["高度"])<.06,"逐分钟采样与解析式不符")
    return {"纬度":纬,"倾角":倾,"观测":表,"采样点":8640,"简化":"理想球形地球，太阳中心过地平线，不计折射及地形。入射平行光、尺寸与距离为示意。"}
