"""仅在内存制造错误，不修改任一原件或生产程序。"""
import sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from 溯源 import *
from 声画 import 校字幕,相关,有声,np
def 测试():
    d=本处/'复验记录'/('反例'+datetime.now().strftime('%Y%m%d%H%M%S%f')+'.json')
    rows=[]
    def 拒绝(名,fn,why):
        try:fn()
        except ValueError as ex:msg=str(ex)
        else:msg='未拒绝'
        rows.append(dict(案例=名,预期拒绝原因=why,实际=msg,符合=msg==why))
    for k,n in [('半径',首号),('公转',查封()['任务'])]:
        a=根/'自主选题/制作任务'/n;b=根/'星球动画/制作任务'/n
        正=收片(n)
        e=正['原表'];f=读(a/'分镜.json');r=读(a/'研究.json');w=读(a/'脚本.json')
        axis=读(b/'时间轴.json')['镜头'];s=(b/'字幕.srt').read_text()
        校字幕(s,axis)
        拒绝(k+'改方向',lambda:对题(dict(f,较大=e['较小']),e),'题面或结论不符')
        拒绝(k+'错倍数',lambda:对题(dict(f,约倍数='9.99'),e),'题面或结论不符')
        拒绝(k+'错列',lambda:研究核对(dict(r,列名='Sidereal Rotation Period'),e),'研究版本或来源')
        拒绝(k+'伪造量值',lambda:对题(dict(f,数值=[1,2]),e),'实际量值不符')
        v=copy.deepcopy(f);v['镜头'][1]['证据']=f['镜头'][2]['证据']
        拒绝(k+'错引证据',lambda:逐镜(v,r,w,axis,e),'逐镜证据错位')
        v=copy.deepcopy(axis);v[1]['首帧']+=1
        拒绝(k+'一帧空隙',lambda:逐镜(f,r,w,v,e),'时间轴偏移或错镜')
        拒绝(k+'外置字幕错字',lambda:校字幕(s.replace('金星','土星',1),axis),'字幕文字')
        拒绝(k+'时码偏移',lambda:校字幕(s.replace('00:00:05,','00:00:06,'),axis),'时码漂移')
        拒绝(k+'漏尾字幕',lambda:校字幕(s.strip().rsplit('\n\n',1)[0],axis),'条数')
        拒绝(k+'伪造清单',lambda:完整(b,{'字幕.srt':'0'*64}),'清单摘要异常 字幕.srt')
    拒绝('静音',lambda:有声(np.zeros(48000),.004),'疑似空声轨')
    x=np.repeat(np.arange(1,101,dtype=float)/100,480)
    拒绝('错位包络',lambda:相关(x,np.roll(x,24000)),'旁白不同步')
    out=dict(时间=时(),范围='验收器内存反例，未注入生产程序',正常收片数=2,数量=len(rows),符合数=sum(x['符合'] for x in rows),详情=rows)
    写(d,out);print(d.name,out['符合数'],out['数量'])
    需(out['符合数']==out['数量'],'反例未全部拒绝')
if __name__=='__main__':测试()
