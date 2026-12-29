"""在隔离区构造缺陷；使用同一原片音轨的局部替换，不取外部素材。"""
from 证据 import 属性,需,新建,演练,读稿,项目,媒体命令,写,指纹,相对,字幕表,解码


def 时间码(n):
    return f"{n//3600000:02d}:{n//60000%60:02d}:{n//1000%60:02d},{n%1000:03d}"


def 制作(d,b):
    需(演练 and b["任务"].startswith("任务989dc4a9"),"仅限月球隔离反例")
    源=项目/b["成片"]
    _,info=解码(源)
    镜,表=读稿(b,info["帧数"])
    表[0]["字"]="这个孤立字幕故意与第一镜不一致。"
    for k in ("起","止"):
        表[1][k]+=800
    text="\n\n".join(f'{i+1}\n{时间码(u["起"])} --> {时间码(u["止"])}\n{u["字"]}' for i,u in enumerate(表))+"\n"
    写(d/"错字偏移.srt",text)
    # 第3镜静音，第4镜用第一镜声音替换，其他时间不变。
    a,b0,c0=[镜[i]["起"]*48 for i in (2,3,4)]
    链=(f"[0:a:0]asplit=3[p][q][r];[p]atrim=end_sample={a},asetpts=PTS-STARTPTS[x];"
       f"anullsrc=r=48000:cl=mono,atrim=end_sample={b0-a}[y];"
       f"[q]atrim=end_sample={c0-b0},asetpts=PTS-STARTPTS[z];"
       f"[r]atrim=start_sample={c0},asetpts=PTS-STARTPTS[w];"
       "[x][y][z][w]concat=n=4:v=0:a=1[out]")
    p=d/"成片.mp4"
    cmd=["/opt/homebrew/bin/ffmpeg","-nostdin","-v","error","-xerror","-threads","1","-filter_complex_threads","1",
         "-protocol_whitelist","file,pipe","-f","mov","-i",str(源),"-filter_complex",链,
         "-map","0:v:0","-map","[out]","-c:v","copy","-c:a","aac","-ar","48000","-b:a","160k",
         "-metadata","comment=隔离演练含故意错配与静音，禁止作正式成片","-fs","24000000","-n",str(p)]
    媒体命令(cmd)
    需(指纹(p)!=指纹(源),"负例生成异常")
    写(d/"注入记录.json",{**属性,"命令":cmd,"媒体":相对(p),"摘要":指纹(p),"原片摘要":指纹(源),
         "字幕摘要":指纹(d/"错字偏移.srt"),"改动":["第一镜替换外置字幕","第二镜外置字幕整体延迟800毫秒",
         "第三镜整段静音","第四镜替换为片头声音"],"画面处理":"视频流复制，未重制烧录字幕"})
    return p,字幕表((d/"错字偏移.srt").read_text())


def 断言(rows):
    from 比对 import 归一,差异
    from 证据 import 解析,试制,星球
    def 挡(fn):
        try: fn()
        except (ValueError,FileNotFoundError): return True
        return False
    check={
       "字幕文本替换":"字幕与时间轴原文不同" in rows[0]["疑点"],
       "字幕偏移":"字幕时码偏移" in rows[1]["疑点"] and rows[1]["字幕减镜界毫秒"]==[800,800],
       "静音阻断幻听":"近静音，疑似整镜漏读" in rows[2]["疑点"] and rows[2]["波形"]["有效毫秒"]<80,
       "音轨错配":"声文错配候选" in rows[3]["疑点"],
       "繁转简":"总是"==归一("總是")["结果"],
       "同音不擅自改写":差异("天平动","天平洞")[0]["同音提示"]=="同音" and 归一("天平洞")["结果"]=="天平洞",
       "英文字母":"average"==归一("ＡＶＥＲＡＧＥ")["结果"],
       "数字与度符号":归一("二十三点四度")["结果"]==归一("23.4°")["结果"]=="23.4度",
       "千米和万位":归一("六万九千九百一十一千米")["结果"]==归一("69,911 千米")["结果"]=="69911千米",
       "错位单元格保留":归一("B 二")["结果"]=="b2" and 归一("B12")["结果"]=="b12",
       "口播和字幕分列":rows[0]["实际字幕"]["字"]!=rows[0]["设计字幕"]==rows[0]["口播"],
       "任务越界拒绝":挡(lambda:试制("../任务")) and 挡(lambda:星球("/tmp")),
       "重复键拒绝":挡(lambda:解析('{"字":1,"字":2}')),
       "无真实分数":属性["人工总分"] is 属性["人工评价"] is None and 属性["演练"] and not 属性["自动发布"]
    }
    return check
