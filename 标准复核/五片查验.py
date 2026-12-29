"""从工作室根目录执行 python3 -IB 标准复核/五片查验.py。只读源文件，拒绝覆盖已有实测。"""
from pathlib import Path
from datetime import datetime
from PIL import Image,ImageDraw,ImageFont
import hashlib, json, subprocess, re, os
from collections import Counter
根=Path.cwd()
输出=根/"标准复核"
assert Path(__file__).resolve().parent==输出 and not 输出.is_symlink()
批次=输出/("抽帧"+datetime.now().strftime("%Y%m%d%H%M%S"))
批次.mkdir()
页=根/"本轮看片"
def 摘要(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def 读取(p):
    return json.loads(p.read_text())
def 存档(p,obj):
    with p.open("x") as stream:
        json.dump(obj,stream,ensure_ascii=False,indent=2)
        stream.write("\n")
def 执行(args):
    env=dict(os.environ)
    env.pop("FFREPORT",None)
    result=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,env=env,timeout=240)
    if result.returncode: raise Exception(result.stderr.decode()[-1000:])
    return result.stdout,result.stderr.decode()
def 解析时间(t):
    h,m,s,ms=map(int,re.split("[:,]",t))
    return ((h*60+m)*60+s)*1000+ms

网页=页/"本轮看片.html"
片单=json.loads(re.search(r'<script id="catalog" type="application/json">(.*?)</script>',网页.read_text(),re.S)[1])["films"]
清单=读取(页/"定版清单.json")
assert [i["name"] for i in 片单]==["平均半径","公转周期","开源解说","数据解析","四季改稿"]
记录={"开始":datetime.now().astimezone().isoformat(),"页摘要":摘要(网页),"清单摘要":摘要(页/"定版清单.json"),
      "说明":"源文件及外置字幕逐项复查。FFprobe 解码计帧，FFmpeg 串行读取音视频，按看片页的镜内帧号从原片重取 RGB 缩图，测全轨响度和真峰。帧号从零计。原质检与本次读数分列，不收集或代填人工分数。",
      "程序摘要":摘要(Path(__file__)),"片目":[]}
for i,item in enumerate(片单):
    n=item["name"]
    files={k:(页/v).resolve() for k,v in item["urls"].items()}
    assert all(p.is_relative_to(根) and 摘要(p)==item["hashes"][k] for k,p in files.items())
    v=files["video"]
    assert 摘要(v)==清单[n]["成片摘要"] and 摘要(files["delivery"])==清单[n]["交付摘要"]
    m,e=执行(["ffprobe","-v","error","-threads","1","-count_frames","-show_entries","stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,duration,nb_read_frames,channels,sample_rate","-of","json",str(v)])
    assert not e.strip(),e
    streams=json.loads(m)["streams"]
    video,= [s for s in streams if s["codec_type"]=="video"]
    audio,= [s for s in streams if s["codec_type"]=="audio"]
    assert int(video["nb_read_frames"])==item["frames"]
    frames=[j["frame"] for j in item["shots"]]
    sel="select="+"+".join("eq(n\\,"+str(j)+")" for j in frames)+",scale=640:360:flags=lanczos,format=rgb24"
    data,logs=执行(["ffmpeg","-nostdin","-hide_banner","-nostats","-xerror","-threads","1","-filter_threads","1","-i",str(v),"-map","0:v:0","-vf",sel,"-fps_mode","passthrough","-c:v","rawvideo","-threads","1","-f","rawvideo","pipe:1","-map","0:a:0","-af","ebur128=peak=true:framelog=verbose","-f","null","-"])
    size=640*360*3
    assert len(data)==len(frames)*size
    loud=logs.rsplit("Summary:",1)[-1]
    lu=re.search(r"I:\s+(-?[\d.]+) LUFS",loud)[1]
    peak=re.search(r"Peak:\s+(-?[\d.]+) dBFS",loud)[1]
    subs=re.split(r"\n\s*\n",files["sub"].read_text(encoding="utf-8-sig").strip())
    assert len(subs)==len(frames)
    sheet=Image.new("RGB",(1304,8+396*((len(frames)+1)//2)),"#141c2a")
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.load_default(size=17)
    tests=[]
    for j,shot in enumerate(item["shots"]):
        lab,span,*txt=subs[j].splitlines()
        t0,t1=map(解析时间,span.split(" --> "))
        assert int(lab)==j+1 and "".join(txt)==shot["text"] and shot["start"]<=frames[j]/24<shot["end"]
        gap=round(max(abs(t0-1000*shot["start"]),abs(t1-1000*shot["end"])),4)
        tests.append({"镜":j+1,"帧":frames[j],"起止毫秒":[t0,t1],"边界最大差毫秒":gap,"字幕":"".join(txt),"字每秒含标点":round(len(shot["text"])*1000/(t1-t0),2)})
        x=8+648*(j%2);y=8+396*(j//2)
        draw.text((x+4,y+3),f"{j+1:02d}    {t0/1000:.3f} - {t1/1000:.3f} s     /     F{frames[j]:04d}",fill="#a3e2ea",font=font)
        sheet.paste(Image.frombytes("RGB",(640,360),data[j*size:(j+1)*size]),(x,y+27))
    fn=批次/(str(i+1)+"·"+n+".jpg")
    sheet.save(fn,quality=94,subsampling=0)
    qc=读取(files["qc"])
    entry={"片名":item["title"],"原件":str(v.relative_to(根)),"摘要":摘要(v),"流":streams,
           "解码声画时长差毫秒":round(1000*abs(float(video["duration"])-float(audio["duration"])),4),
           "测得综合响度LUFS":float(lu),"测得真峰dBTP":float(peak),"抽帧图":fn.name,"图摘要":摘要(fn),
           "外置字幕与片单逐条同文":True,"逐镜":tests,"原质检":{k:qc.get(k) for k in ["通过","检查","黑帧","疑似闪帧"]}}
    记录["片目"].append(entry)
    print(fn,video["nb_read_frames"],lu,peak,max(x["边界最大差毫秒"] for x in tests),max(x["字每秒含标点"] for x in tests),flush=True)
记录["结束"]=datetime.now().astimezone().isoformat()
存档(批次/"声画实测.json",记录)
