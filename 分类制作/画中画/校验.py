"""只读预检。禁止从这里启动生产、写任务或创建缓存。"""
import argparse,sys,os,json
from pathlib import Path
if os.environ.get('画中画预检')!='只读' or Path.cwd()!=Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/画中画'):
    raise SystemExit(2)
sys.path.insert(0,str(Path.cwd()/'程序'))
from 核权 import 核验,需,非空,根,规,示例题,读,版本表,摘要
def 验():
    parser=argparse.ArgumentParser(allow_abbrev=False,description='本地画中画只读预检')
    parser.add_argument('--主题',required=True)
    parser.add_argument('--原背景',action='store_true')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--演练',action='store_true')
    mode.add_argument('--清单')
    args=parser.parse_args()
    需(非空(args.主题,24),'主题需为1至24个可打印字符，首尾无空白')
    version=版本表()
    if args.演练:
        task='任务da2bb1afd8f14d1783785ddef6cb4216' if args.原背景 else '任务2fd2f9baa8d54c86af35c90c27a71c25'
        target=规(根/'生产任务'/task)
        spec=读(target/'任务.json')
        需(spec['演练'] is True and 读(target/'版本.json')==version and spec['版本']==摘要(version),'演练基线与当前生产版本不符')
        result=核验(规(target/'演练输入'),'清单.json',示例题,True)
        需(result['清单SHA256']==spec['清单SHA256'],'演练清单指纹不符')
        说明='只读校验已渲染演练的输入与版本。内部固定光影示例，非真人。'
    else:
        需(not args.原背景,'原背景参数仅供演练，实拍在清单中指定')
        需(args.清单 and args.清单.startswith('素材/'),'缺料。请提供 --清单 素材/清单.json 以及已核权的讲解视频、主画面、补镜、时码字幕和凭证，或显式 --演练')
        result=核验(规(根/'素材'),args.清单[3:],args.主题,False)
        说明='仅核验本地声明、指纹、媒体及时间轴，待人工复查授权真实性。'
    print(json.dumps({'校验通过':True,'仅校验':True,'演练':args.演练,'主题':result['配置']['主题'],'背景':result['配置']['背景'],'帧数':result['总帧'],'镜头数':len(result['镜头']),'生产版本':摘要(version),'说明':说明},ensure_ascii=False))
if __name__=='__main__':
    try:验()
    except Exception as exc:
        print(json.dumps({'校验通过':False,'仅校验':True,'错误':str(exc)[:260]},ensure_ascii=False),file=sys.stderr)
        sys.exit(2)
