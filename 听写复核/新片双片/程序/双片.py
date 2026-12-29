from pathlib import Path
import sys,signal,shutil,fcntl,json,os
本处=Path(__file__).resolve().parent
本区=本处.parent
记录=本区/'听写记录'
sys.path[:0]=[str(本区.parent/'程序'),str(本处)]
import 证据 as E
from 证据 import 需,正规,指纹,读,时间,解码,项目,根,属性,相对,摘要
from 听取 import 单路
旧区=E.区
E.区=本区
写=E.写
清单=项目/'本轮人审/新片复审/收录证据.json'
清码='5fc00c623476182d4a84bb09431f4612b04558b9a6c7d04cc147b995c02179b3'
需(本区==根/'新片双片' and sys.flags.isolated and sys.dont_write_bytecode and os.environ['TMPDIR']==str(本区/'临时')+'/' and not E.演练,'仅限本机隔离调用')
def 绑定():
    需(指纹(清单)==清码,'收录清单出现变化')
    films=读(清单)['影片']
    需([f['id'] for f in films]==['制作202612291906517aba0dac','公转精讲第1次'],'收录非预期双片')
    for name,f in zip(('新仓','公转'),films,strict=True):
        p=正规(项目/f['files']['video'].removeprefix('../../'))
        需(指纹(p)==f['sha']==f['hashes']['video'] and p.stat().st_size==f['size'],'成片指纹不同')
        raw,meta=解码(p)
        需(指纹(p)==f['sha'] and meta['帧数']==f['frames'] and abs(meta['解码秒']*1000-f['ms'])<1,'音轨或来源变化')
        yield name,f,p,raw,meta
def 超时(*a):raise TimeoutError('单片超时，保留已有记录')
def main():
    signal.signal(signal.SIGALRM,超时)
    需(shutil.disk_usage(本区).free>2*1024**3,'空间不足')
    with 正规(根/'运行缓存/单路锁').open('rb') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        需(not list(记录.iterdir()),'已有记录，禁止重复推理')
        items=list(绑定())
        音码=[m['音频摘要'] for _,_,_,_,m in items]
        需(len(set(音码))==2,'重复音轨')
        for q in 旧区.glob('批次*/*/原转写.json'):需(读(q)['音频摘要'] not in 音码,'音轨已转写')
        写(记录/'计划.json',{**属性,'开始':时间(),'收录摘要':清码,'音频摘要':音码,'调用上限':2,'程序':{相对(p):指纹(p) for p in [本处/'双片.py',本处/'离线.sh']+[E.程序/(k+'.py') for k in ('盲听','证据','听取','比对')]}})
        signal.alarm(75)
        with 单路(记录) as model:
            for name,f,p,raw,meta in items:
                signal.alarm(75)
                print(时间(),name,'音轨核对通过，单次盲听开始',flush=True)
                写(记录/(name+'解码.json'),{'任务':f['id'],'成片':相对(p),'成片摘要':f['sha'],**meta})
                result=model.识别(raw)
                写(记录/(name+'原转写.json'),result)
                print(时间(),name,'推理秒',result['推理秒'],'样本数',result['样本数'],flush=True)
                需(指纹(p)==f['sha'],'原片变更')
            需(model.次数==2,'次数异常')
        signal.alarm(0)
        写(记录/'盲听完成.json',{**属性,'结束':时间(),'调用次数':2,'摘要':{p.name:指纹(p) for p in sorted(记录.iterdir())}})
if __name__=='__main__':main()
