"""在内存副本和本目录临时文件中注入错误。不会改动任务或交付。"""
from 核准 import *
from 批处理 import 批次号,验证提交,写入字幕
from 验片 import 校帧,校包,校流,探,包表,边界
from copy import deepcopy
import tempfile
from unittest.mock import patch

def 执行():
    data=[]
    def case(name,f,expected=None):
        try:
            val=f()
            需(val is not False,'正例未满足')
            ok=expected is None
            desc='通过' if ok else '应拒绝却接受'
        except Exception as exc:
            ok=bool(expected and expected in str(exc))
            desc=str(exc)
        data.append({'用例':name,'预期':'拒绝' if expected else '通过','通过':ok,'实际':desc})
    c=核对()
    sub=读(剪辑/'字幕.json')
    ts=[读(p) for p in [任务/'任务.json',任务/'交付.json',任务/'06号素材管理第1次/素材.json',任务/'11号质量评估师第1次/质检.json']]
    case('原版授权与全部16项',lambda:授权(*ts))
    case('锁定12份输入并比对交付副本',lambda:核对()==c)
    case('选取竖方两种比例',lambda:选择('9:16,1:1')==['竖屏','方屏'])
    case('中文规格与单选',lambda:选择('横屏，方屏')==['横屏','方屏'] and 选择('竖屏')==['竖屏'])
    case('单选横版与全选',lambda:选择('16:9')==['横屏'] and 选择('16:9,9:16,1:1')==list(尺寸))
    case('重复规格别名',lambda:选择('9:16,竖屏'),'画幅重复')
    for label,x in [('非支持画幅','4:3'),('全量4K请求','4K'),('网络地址','https://invalid.example'),('画幅为空','')]:
        case(label,lambda:选择(x),'仅限')
    case('恢复目录穿越',lambda:批次号('../成片'),'编号错误')
    case('非本目录路径',lambda:安全(片),'路径异常')
    case('恰好超预算',lambda:预算(上限-5,10**10,5),'累计预算')
    case('可用空间不足',lambda:预算(0,1024,1),'可用空间不足')
    case('正常空间预算',lambda:预算(150*1024**2,10**10,235*1024**2))
    for i,k,v,expected in [(0,'用途','公开投放','用途越界'),(0,'联网',True,'用途越界'),(0,'费用上限元',1,'用途越界'),
        (0,'外部素材',['未核实'],'用途越界'),(1,'状态','待审','技术检查'),(1,'版本','旧','任务不匹配'),
        (2,'音乐','未授权','无素材授权'),(2,'发布',True,'无素材授权'),(3,'通过',False,'技术检查')]:
        tmp=deepcopy(ts);tmp[i][k]=v
        case('拒绝被改写的'+k,lambda:授权(*tmp),expected)
    case('拒绝超长字幕',lambda:拆行('字'*30+'，超限。'),'安全宽度')
    case('拒绝无分句点',lambda:拆行('需要人工重写'),'无可用分句点')
    case('分句不破坏小数和单位',lambda:拆行('北纬 40°，白天约 14.8 小时。')==['北纬 40°，','白天约 14.8 小时。'])
    for key,value,fail in [('首帧',99,'时间轴'),('构图','随意','构图契约'),('帧数',1,'时间轴'),('节气',1,'节气'),('文案','伪造','字幕起点')]:
        tmp=deepcopy(c);tmp['镜头'][1][key]=value
        case('修改镜头'+key,lambda:校轴(tmp,sub),fail)
    tmp=deepcopy(c);tmp['实验']['观测'][0]['南']['昼长']=14.84
    case('颠倒南北半球昼长',lambda:校轴(tmp,sub),'日照数据')
    tmp=deepcopy(c);bs=deepcopy(sub);bs[2]['endMs']+=42;tmp['镜头'][2]['字幕']=bs[2]
    case('字幕跨帧漂移',lambda:校轴(tmp,bs),'字幕终点异常')
    case('字幕与校对文件一致',lambda:字幕文本(sub)==(剪辑/'字幕.srt').read_text())
    with patch('核准.指纹',return_value='f'*64):
        case('输入锁指纹失效',核对,'未核准的输入清单')
    real_hash=指纹
    with patch('核准.指纹',side_effect=lambda p:('e'*64 if p==片 else real_hash(p))):
        case('定版片指纹失效',核对,'只读输入改变')
    src=探(片,'-show_streams','-show_format')
    case('原定版画幅与声画',lambda:校流(src,'横屏'))
    wrong=deepcopy(src);wrong['streams'].append({'codec_type':'subtitle'})
    case('叠加第二字幕轨',lambda:校流(wrong,'横屏'),'多余字幕轨')
    case('误把横屏交作方屏',lambda:校流(src,'方屏'),'视频规格')
    wrong=deepcopy(src);wrong['streams'][0]['sample_aspect_ratio']='2:1'
    case('非方形像素变形',lambda:校流(wrong,'横屏'),'视频规格')
    wrong=deepcopy(src);wrong['streams'][1]['duration_ts']-=1
    case('音画差一个采样',lambda:校流(wrong,'横屏'),'时长')
    pkt=包表(片);bad=deepcopy(pkt);bad[-3]['data_hash']='被换过'
    case('替换AAC包',lambda:校包(bad,pkt),'AAC 包')
    bad=deepcopy(pkt);bad[90]['pts']+=1
    case('AAC时戳跳变',lambda:校包(bad,bad),'时间戳不连续')
    frames=[dict(pts=3750*i,duration=3750) for i in range(1064)]
    case('视频时基精确到帧',lambda:校帧(src['streams'][0],frames))
    frames[510]['pts']+=1
    case('中途偏移一个时基',lambda:校帧(src['streams'][0],frames),'时间戳')
    with tempfile.TemporaryDirectory(dir=根/'测试',prefix='隔离') as td:
        d=Path(td)
        写入字幕(c,'竖屏',d)
        case('十条字幕每条两行且无正文变化',lambda:all(x['text'].count('\n')==1 and x['text'].replace('\n','')==y['text'] for x,y in zip(读(d/'复核资料/字幕.json'),sub)))
        写(d/'提交.json',{'版本':{},'批次':'内部','画幅':'竖屏','文件':{}})
        case('已提交内容不一致',lambda:验证提交(d,'竖屏',{'批次':'内部','版本':{}}),'文件改变')
        case('跨版本恢复',lambda:验证提交(d,'竖屏',{'批次':'内部','版本':{'新版':True}}),'提交版本')
        case('碰撞禁止覆盖',lambda:写(d/'提交.json',{}),'File exists')
        link=d/'别名';link.symlink_to(d/'提交.json')
        case('拒绝符号链接',lambda:安全(link),'链接')
    complete=sorted((根/'运行记录').glob('版*/完成.json'))
    if complete:
        done=读(complete[-1]);d=根/'成片'/done['批次']
        spec=读(complete[-1].parent/'任务.json')
        for k in done['技术检查']:
            case(k+'提交文件全量摘要',lambda:验证提交(d/k,k,spec))
            if k=='横屏':continue
            marks=读(d/k/'文字边界.json')
            case(k+'十镜头中尾实测边界',lambda:边界(c,k,marks))
            tmp=deepcopy(marks);tmp[11]['测量'][2][1]=32
            case(k+'标题撞边',lambda:边界(c,k,tmp),'文字边界')
            tmp=deepcopy(marks);tmp[1]['测量'].insert(0,tmp[1]['测量'][-2]);tmp[1]['测量'].insert(1,tmp[1]['测量'][-1])
            case(k+'重复烧字',lambda:边界(c,k,tmp),'字幕重复')
            tmp=deepcopy(marks);tmp[3]['测量'][1][1:]=tmp[3]['测量'][0][1:]
            case(k+'文字互相遮挡',lambda:边界(c,k,tmp),'文字相撞')
            case(k+'缺少尾帧测量',lambda:边界(c,k,marks[:-1]),'缺少头中尾')
    report=根/'测试'/('回归'+新号());report.mkdir()
    ok=sum(x['通过'] for x in data)
    写(report/'结果.json',{'测试脚本':指纹(Path(__file__)),'程序':环境()['程序'],'批次':done['批次'] if complete else None,'通过':ok,'总数':len(data),'结果':data})
    lines=['# 多画幅自动回归',f'\n{时间()}，通过 {ok}/{len(data)}。输入错误仅注入内存副本或隔离临时目录。\n',
        '| 用例 | 预期 | 实际 | 结果 |','|---|---|---|---|']
    for t in data:
        result='通过' if t['通过'] else '失败'
        lines.append(f'| {t["用例"]} | {t["预期"]} | {t["实际"]} | {result} |')
        if not t['通过']:print(t)
    (report/'自动测试报告.md').write_text('\n'.join(lines)+'\n')
    print(f'自动回归 {ok}/{len(data)}',report)
    return int(ok!=len(data))
