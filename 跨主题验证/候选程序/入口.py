from 基础 import *
from 实验 import 参数实验,实测截图,半球实验

def 预检():
    d=新记录("工具实测")
    print(d,flush=True)
    表=技能()
    版本号=环境()
    x=参数实验("ice tea")
    y=参数实验("red star")
    需(x["查询"]!=y["查询"],"输入变化无效")
    图=实测截图(x,d)
    a,b=[半球实验(v,23.44) for v in (30,45)]
    需(a["观测"]!=b["观测"],"实验不能随纬度变化")
    语=旧.音频导演({"脚本":{"句子":[{"字幕":"核验离线实验。","口播":"核验离线实验。"}]},"素材":{"发布":False}},d,{"用途":私用,"最大帧数":144})
    执行(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=black:s=320x180:r=24:d=2","-f","lavfi","-i","anullsrc=r=48000:cl=mono:d=2","-c:v","libx264","-c:a","aac",d/"黑场静音.mp4"])
    负=检.分析(d/"黑场静音.mp4",d/"旁白.wav",d,[],48)
    需(not 负["通过"] and all(not 负["检查"][k] for k in ["黑场","静音","字幕区域有字","旁白对齐"]),"反例未拒绝")
    import ctypes
    库=ctypes.CDLL('/usr/lib/libsandbox.dylib')
    库.sandbox_check.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int]
    def 禁写(p):
        return 库.sandbox_check(os.getpid(),b"file-write-data",1,os.fsencode(p))!=0
    区域={d.name:禁写(d) for d in [稳定,根.parent/"产出视频",根.parent/"知识库",资料区,程序,输出,记录]}
    写(d/"只读检查.json",区域)
    print(区域)
    需(all(区域[k] for k in ["代码库","产出视频","知识库","验收资料","候选程序"]) and not 区域["生产任务"] and not 区域["运行记录"],"沙盒写入边界错误")
    写(d/"工具报告.json",{"版本":版本号,"候选技能":表,"禁止写入":区域,"本机实验":[x,y],"本地截图摘要":图,"数值实验":[a,b],"旁白":语,"黑场静音":负})
    print(版本号,区域,语["总帧"],图)

if __name__=="__main__":
    环境()
    if sys.argv[1:]==["工具实测"]:预检()
    else:
        from 调度 import 入口
        入口()
