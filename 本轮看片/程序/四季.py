"""只读指定工作台交付和两次隔离浏览器记录。单独交叉验证，不访问工作台草稿库。"""
import re,json
from datetime import datetime
from fractions import Fraction
from 收录 import 根,正规,内容,指纹,读,需,摘要,唯一,核清单
任务='任务2e9994d81936eacfbbdb4b07d68f2dc7'
原任务='任务e0c840c685374abeb99e084be25d79b3'
批次='批次202612270036487df03a478db1'
来源=根/'跨主题验证/生产任务'/原任务/'03号研究员第2次/研究.json'
交付目录=根/'改稿试制/试制任务'/任务
证据路径=[根/'工作台升级/验证记录'/('浏览器实测'+b)/(n+'日志.txt') for b in ('647007','50f410') for n in ('服务','运行')]
生产日志=根/'改稿试制/运行记录'/任务/'尝试1/运行.log'
原锁=根/'改稿试制/资料/原件锁.json'
关联=[*证据路径,生产日志,来源,原锁,根/'质量评测/正式记录'/批次/'四季/结果.json']
def 编码摘要(x):
    return 摘要(json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode())
def 核对工作台(a,t,texts):
    service,run,restart,replay=texts
    c=a['草稿'];n=a['任务']
    需(n==任务 and c['id']=='d3f3fff35a90cf6e3' and c['version']==2 and c['rev']==9 and c['film']=='e0c840c6' and
       '任务'+编码摘要([c['id'],c['binding'],c['version']])[:32]==n,'工作台候选或版本绑定不符')
    名='导出稿'+编码摘要(c)[:24]+'.json'
    需(all(s in run for s in ('浏览器实测647007','本轮候选 '+c['id'],'通过 Chrome 真实鼠标事件','通过 实际导出十镜与已完成步骤相同',
       '导出文件 '+名+' 修订 9','失败 响应超时 Runtime.evaluate')),'首次点击、导出稿或中断记录不匹配')
    需(all('原始正式全批核查 '+批次+' 退出码 0 完整通过 True' in s and '本次服务已停' in s for s in (service,restart))
       and '单路出样' not in restart and '浏览器实测50f410' in replay,'两次服务批次不符')
    需('单路出样 '+n+' 版本 2 修订 9 调用次数 1' in service and '后端退出码 0 任务 '+n in service and
       re.findall(r'(?m)^(\S+) ready (\S+) [0-9.]+ 秒 ([a-f0-9]{64})$',service)==[(a['时间'],n,a['摘要'])],'服务交付记录不符')
    需(datetime.fromisoformat(run.split('收尾 ')[-1].strip())<datetime.fromisoformat(a['时间'])<
       datetime.fromisoformat(replay.split()[1])<datetime.fromisoformat(restart.split()[0]),'两次运行时间顺序不符')
    y=re.findall(r'通过 新片实际播放，文本及时长核实 (\{.*\})',replay)
    需(len(y)==1 and '失败 ' not in replay and all(s in replay for s in ('通过 重启后有本次新片，仍待本人复核',
       '通过 按新版时码跳播','通过 回看原片，原文和原时码未改','通过 新片单独展示技术检查和人工待审','隔离浏览器退出 0','收尾 ')),'缺复播、跳镜或回看证据')
    b=json.loads(y[0],object_pairs_hook=唯一)
    需(b['task']==任务 and b['src'] is True and b['frames']==a['帧数']==1062 and b['duration']==44.25
       and .5<b['time']<93/24 and b['caption']==t['镜头'][0]['字幕']['text'] and b['shot2']==t['镜头'][1]['首帧']==93,'复播对象或时间轴不匹配')
    return dict(出样批次='647007',候选=c['id'],版本=2,修订=9,导出标识=名,首次浏览器='等待超时，服务随后完成交付',
                交付时间=a['时间'],复播批次='50f410',复播进度秒=b['time'],第二镜首帧=93,回看原片=True,新稿事实复核='待本人审查')
def 核四季(p,d,a,t,q):
    需(d==交付目录 and a['任务']==任务 and a['成片']==str((d/'成片.mp4').relative_to(根)) and
       a['摘要']==p['成片摘要']==a['文件']['成片.mp4']=='8ff71197a80a1f1c149c6c4b75f212df03e31895b0caec00c7d90c37279ea285'
       and p['交付摘要']=='e17a1ea12efebf7ed1f96a039bae6b3ca4bbf3382d60e577e2b8f2de0ca697d2','四季指定交付不符')
    需(p['关联证据']=={str(f.relative_to(根)):指纹(f) for f in 关联},'工作台记录或来源摘要变化')
    需(a['原任务']==原任务 and a['原件清单摘要']==指纹(原锁) and a['人工总分'] is a['人工评价'] is None
       and a['发布'] is a['自动发布'] is a['事实已核实'] is a['外发'] is False and a['费用元']==0 and
       a['用途']=='本人本机私用非商业评估' and a['程序版本']['基线']=='4bb1abc','用途或人工状态不符')
    核清单(d,a['文件'],['成片.mp4','字幕.srt','时间轴.json','质检.json','十镜总览.jpg','草稿.json','时间戳.json'])
    需(q==a['质检'] and q['帧数']==t['总帧']==a['帧数'] and q['人工总分'] is None and q['发布'] is q['事实已核实'] is False
       and {'逐帧时间戳','逐包音频时码','字幕为当前稿','单行版面安全区','十镜语音与排镜'}<=set(q['检查']),'新稿质检不符')
    c=a['草稿']; ref=读(关联[-1]); old=来源.parent.parent; media=old/'10号视频剪辑师第1次'
    lock=读(原锁)
    for f in (old/'交付.json',media/'时间轴.json',media/'成片.mp4',根/'跨主题验证/验收资料/四季科普.json'):
        需(指纹(f)==lock[str(f.relative_to(根))],'原稿锁定文件不符')
    需(读(来源)['选题']['资料摘要']==lock['跨主题验证/验收资料/四季科普.json'] and
       c['binding']==[原任务,读(old/'交付.json')['版本'],指纹(media/'成片.mp4'),批次]==
       [ref['原证据']['任务'],ref['原证据']['生产版本'],ref['成片摘要'],ref['批次']] and
       ref['技术通过'] is True and ref['模拟'] is False and c['binding'][2]!=a['摘要'],'原片与稿件版本不一致')
    prev=读(media/'时间轴.json')
    lines=lambda obj:[[m['口播'],m['字幕']['text']] for m in obj['镜头']]
    需(len(t['镜头'])==len(prev['镜头'])==10 and c==读(d/'草稿.json') and c['lines']==lines(t) and prev['总帧']==a['原帧数']==1064
       and [i for i,(x,y) in enumerate(zip(lines(t),lines(prev)),1) if x!=y]==a['重制镜头']==[1],'新稿与逐镜改动不符')
    log=[json.loads(s,object_pairs_hook=唯一) for s in 内容(生产日志).decode().splitlines()]
    需(log[0]['任务']==任务 and log[0]['版本']==c['version'] and log[0]['修订']==c['rev'] and
       log[-2]['检查']==q['检查'] and log[-1]['事件']=='已提交' and log[-1]['摘要']==a['摘要'],'制作日志不符')
    ticks=读(d/'时间戳.json'); audio=ticks['音频']; video=ticks['视频']; tb=Fraction(ticks['视频时基'])
    需(len(video)==1062 and all(pts*tb==Fraction(i,24) and length*tb==Fraction(1,24) for i,(pts,length) in enumerate(video))
       and ticks['音频时基']=='1/48000' and len(audio)==q['音频包数'] and ticks['音频首包跳过采样']==[1024] and audio[0][0]==-1024
       and all(sum(x)==y[0] for x,y in zip(audio,audio[1:])) and sum(audio[-1])==1062*2000,'帧时码或音频包不连续')
    return 核对工作台(a,t,[内容(f).decode() for f in 证据路径])
