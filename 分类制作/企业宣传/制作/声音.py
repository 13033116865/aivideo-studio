from 核权 import *
import wave

def 存波(p,x):
    需(x.size and np.isfinite(x).all() and np.max(np.abs(x))<.98,"空声或混音削波")
    with wave.open(str(p),"wb") as f:
        f.setparams((1,2,48000,0,'NONE','not compressed'))
        f.writeframes(np.rint(x*32767).astype('<i2').tobytes())

def 取波(p):
    with wave.open(str(p),'rb') as f:
        需((f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,48000),'旁白规格不符')
        return np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('float32')/32768

def 对齐(s,d,c):
    片=d/'原声';片.mkdir()
    r=旧.音频导演(s,片,c)
    x=取波(片/'旁白.wav')
    轨=s['脚本']['混音']
    分段=[];切口=[];首=0
    for m in r['时码']:
        n=m['帧数'];k=m['首帧']*2000
        帧=(max(36,n)+5)//6*6
        分段.append(np.pad(x[k:k+n*2000],(0,(帧-n)*2000)))
        m.update(首帧=首,帧数=帧)
        切口.append(首)
        m['字幕'].update(startMs=round(首*1000/24),endMs=round((首+帧)*1000/24))
        首+=帧
    需(首<=c['最大帧数'],'节拍对齐后预算超限')
    人=np.concatenate(分段)*轨['旁白']
    提示=np.zeros_like(人)
    # 以噪声和指数衰减模拟纸页划动及快门触点，不构造旋律。
    随=np.random.default_rng(517)
    for i,f in enumerate(切口[1:]):
        n=8400; t=np.arange(n)/48000
        z=随.normal(size=n)
        g=np.convolve(z,np.hanning(23),'same')/6
        波=.15*g*np.sin(np.pi*np.arange(n)/n)**3+.23*z*np.exp(-np.maximum(0,t-.10)*360)*(t>=.10)
        起=f*2000-4800
        提示[起:起+n]=波*轨['提示音']
    存波(d/'人声.wav',人);存波(d/'提示音.wav',提示);存波(d/'旁白.wav',人+提示)
    r.update(总帧=首,切点帧=切口,节拍格帧=6,混音=轨,提示音='自制纸声触点，独立干声轨；无音乐')
    return r
