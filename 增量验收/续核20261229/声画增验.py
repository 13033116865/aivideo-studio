import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
import numpy as np
from PIL import Image
def srt(p):
    def ms(x):
        h,m,s,d=map(int,re.split('[:,]',x));return ((h*60+m)*60+s)*1000+d
    out=[]
    for i,part in enumerate(path(p).read_text().strip().split('\n\n'),1):
        no,t,body=part.split('\n',2)
        a,b=map(ms,t.split(' --> '))
        assert int(no)==i and b>a and a==(out[-1]['endMs'] if out else 0)
        out.append(dict(text=body,startMs=a,endMs=b,timestampMs=None,confidence=None))
    return out
def decode(key):
    f=films[key]; m=f/'成片.mp4'; v=f/'验收'
    qc=read(v/'技术质检.json'); pub=read(f/'交付.json'); tl=read(f/'时间轴.json')
    assert digest(m)==qc['成片摘要']==pub['视频摘要']
    assert pub['作品']==f.name and pub['技术通过'] is qc['通过'] is True and pub['人工评分'] is None
    assert len(qc['检查'])==18 and all(x is True for x in qc['检查'].values())
    seq=tl['镜头']; caps=srt(f/'字幕.srt')
    assert caps==read(f/'字幕.json')==[s['字幕'] for s in seq]
    assert [s['text'] for s in caps]==[s['字幕'] for s in read(f/'脚本.json')['镜头']]==[s['文案'] for s in seq]
    n=tl['总帧'];assert n==qc['帧数']==({'研读':683,'补边':1202}[key])
    base=['-protocol_whitelist','file','-f','mov','-i',str(m)]
    probe=json.loads(sp.check_output(['ffprobe','-v','error',*base,'-show_entries','stream=codec_type,codec_name,width,height,avg_frame_rate,pix_fmt,sample_rate,channels,nb_frames,duration,start_time:format=duration','-of','json']))
    video,audio=probe['streams']
    assert (video['codec_name'],video['width'],video['height'],video['avg_frame_rate'],video['pix_fmt'],audio['codec_name'],audio['sample_rate'])==('h264',1920,1080,'24/1','yuv420p','aac','48000')
    assert int(video['nb_frames'])==n and all(abs(float(x['duration'])-n/24)<.001 for x in (video,audio,probe['format']))
    index={};e=[];last=0;rows=[]
    for i,(s,c,u) in enumerate(zip(seq,caps,qc['抽帧'],strict=True)):
        a=s['首帧'];b=a+s['帧数'];mid=(a+b)//2
        assert a==last and b>a and u['帧']==mid and u['预期字幕']==c['text']
        e.extend([abs(a*1000/24-c['startMs']),abs(b*1000/24-c['endMs'])])
        index[mid]=i;last=b
        rows.append(dict(镜=i+1,帧区间左闭右开=[a,b],字幕=c,中帧=mid,原抽帧=str(v/u['截图']),原抽帧摘要=digest(v/u['截图'])))
    assert last==n and max(e)<=.51
    cmd=['ffmpeg','-nostdin','-nostats','-hide_banner','-xerror','-threads','3',*base,
         '-map','0:v:0','-pix_fmt','rgb24','-fps_mode','passthrough','-threads','1','-f','rawvideo','pipe:1',
         '-map','0:a:0','-af','astats=metadata=0:reset=0:measure_perchannel=none:measure_overall=Number_of_samples','-f','null','/dev/null']
    log=D/(key+'完整解码.log');count=0;mask=[];step=1920*1080*3
    with log.open('xb') as err,sp.Popen(cmd,stdout=sp.PIPE,stderr=err) as proc:
        while True:
            data=proc.stdout.read(step)
            if not data:break
            assert len(data)==step
            im=np.frombuffer(data,np.uint8).reshape(1080,1920,3)
            mask.append(np.packbits(im[908:1018,40:1880,1]>160))
            if count in index:
                row=rows[index[count]]
                with Image.open(row['原抽帧']) as ref:
                    arr=np.asarray(ref.convert('RGB'))
                    row.update(当前RGB摘要=raw(data),存档RGB摘要=raw(arr.tobytes()),像素完全相同=bool(np.array_equal(im,arr)),平均通道绝对差=round(float(np.abs(im.astype(np.int16)-arr).mean()),6))
                if not row['像素完全相同']:
                    with (D/(key+'直取第'+str(row['镜'])+'镜.png')).open('xb') as fh:Image.fromarray(im).save(fh,format='PNG')
            count+=1
        rc=proc.wait(timeout=30)
    out=log.read_text(errors='replace')
    num=re.findall(r'Number of samples:\s*(\d+)',out)
    assert rc==0 and count==n and 'audio:' in out and num,(rc,count,out[-900:])
    samples=int(num[-1]);assert 0<=samples-2000*n<1024
    masks=np.stack(mask);lut=np.array([i.bit_count() for i in range(256)],dtype=np.uint8)
    refs=masks[list(index)]
    scores=np.stack([lut[masks&r].sum(axis=1)/np.maximum(1,lut[masks|r].sum(axis=1)) for r in refs],axis=1)
    for i,row in enumerate(rows):
        a,b=row['帧区间左闭右开'];x=scores[a:b];match=x[:,i]
        row.update(字区最低交并比=round(float(match.min()),6),最低点帧=a+int(match.argmin()),非本镜最高交并比=round(float(np.delete(x,i,1).max()),6),字区最相似镜异常帧=(np.where(np.argmax(x,axis=1)!=i)[0]+a).tolist())
    result=dict(时间=now(),作品=f.name,成片=str(m),字节=m.stat().st_size,SHA256=digest(m),字幕摘要=digest(f/'字幕.srt'),交付摘要=digest(f/'交付.json'),质检摘要=digest(v/'技术质检.json'),技术项=qc['检查'],媒体=probe,命令=cmd,日志摘要=digest(log),退出码=rc,完整解码帧=count,音频解码样本=samples,按视频时长折合样本=n*2000,最大字幕边界误差毫秒=round(max(e),6),字幕核对='SRT、字幕 JSON、脚本文案、时间轴、原截图预期同文。RGB 绿通道 >160，横向 [40,1880)，纵向 [908,1018)，逐帧与所有镜中帧亮字掩膜比交并比。仅验证字形稳定和切换，内容另读中帧。',逐镜=rows)
    write(key+'声画.json',result)
    print(key,count,samples,rc,sum(x['像素完全相同'] for x in rows),min(x['字区最低交并比'] for x in rows),sum(len(x['字区最相似镜异常帧']) for x in rows),flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:
        assert k in ('补边','研读')
        decode(k)
