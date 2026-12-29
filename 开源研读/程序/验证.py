"""只读原快照和原成片，重新取证的结果留在新的运行记录。"""
from 公共 import *
from 解析 import 研读,结构,选路,许可
from 策划 import 方案
from 取证 import 载入,采集
from copy import deepcopy
import ast

def 自检(d):
    cases=[]
    def test(title,fn,reject=False):
        try:
            ans=fn()
        except (ValueError,KeyError,SyntaxError,TypeError) as err:
            ok=reject
            result='已拒绝 '+str(err)[:130]
        else:
            ok=not reject and bool(ans)
            result='符合预期' if ok else '意外结果'
        cases.append({'测试':title,'符合':ok,'观察':result})
    def no(title,fn):test(title,fn,True)
    for s in ('../x','a/b.git','a/b?token=','https://github.com/x/y','a/b/c','a/%2e','a:b@x/y','a/b\n'):
        no('拒绝非仓库名 '+repr(s),lambda:仓名(s))
    no('不接受短提交',lambda:版本('4bb1abc'))
    no('不接受外部地址',lambda:采集('yaml/pyyaml',d).页面('blob','https://example.invalid','0'*40))
    no('不允许父级路径',lambda:地址('yaml/pyyaml','0'*40,'../setup.py'))
    for repo,expected,tail in [('yaml/pyyaml','safe_load','loader.get_single_data'),('python-pillow/Pillow','pad','image.resize')]:
        snap,data=载入(repo)
        r=研读(data)
        test(repo+' 离线解析和源码定位',lambda:r['路径'][0]['函数']==expected and r['路径'][1]['调用']==tail and all(r['提交'] in u for u in r['依据'].values()))
        test(repo+' 分镜引用',lambda:all(m['出处'] for m in 方案(r)['镜头']))
        test(repo+' 离线确定性',lambda:研读(载入(repo,r['提交'])[1])==r)
        no(repo+' 错误入口',lambda:研读(data,'missing_function_sample'))
        no(repo+' 错误提交',lambda:载入(repo,'0'*40))
        def bad(k):
            a=deepcopy(data)
            files=a['文件']
            source=r['路径'][0]['文件']
            if k=='跨提交':a['提交']='f'*40
            if k=='无许可':files.pop('LICENSE')
            if k=='无说明':files.pop('README.md')
            if k=='改源码':files[source]['文本']+='\n'
            if k=='外站来源':files[source]['固定页']='https://example.invalid'
            if k=='超限':a['访问'][0]['字节']=40_000_001
            if k=='无效语法':
                files[source]['文本']='def ('
                files[source]['文本摘要']=摘要(b'def (')
            if k=='伪许可':
                files['LICENSE']['文本']+='\nAdditional restriction'
                files['LICENSE']['文本摘要']=摘要(files['LICENSE']['文本'].encode())
            if k=='错误元数据':
                p='setup.py' if 'setup.py' in files else 'pyproject.toml'
                t=files[p]['文本'].replace(r['元数据']['name'],'wrong')
                files[p].update(文本=t,文本摘要=摘要(t.encode()))
            return 研读(a)
        for key in ('跨提交','无许可','无说明','改源码','外站来源','超限','无效语法','伪许可','错误元数据'):
            no(repo+' '+key,lambda:bad(key))
    # 没有为这个内存样例预填任何项目或入口。顶层异常只作为 AST 输入。
    sample={'pkg/sun.py':'raise RuntimeError("data only")\ndef joiner(n):\n    return double(n)\ndef double(n):\n    return str(n+n)\n'}
    _,_,calls,nodes=结构(sample)
    test('第三个内存样例，顶层语句不执行',lambda:选路(calls,nodes,None,'')[0][0]['调用']=='double')
    _,_,calls,nodes=结构({'pkg/a.py':'def f(g):\n    return g(4)\ndef g(x):\n    return x\n'})
    no('参数同名不推断为全局直调',lambda:选路(calls,nodes,None,''))
    _,_,calls,nodes=结构({'pkg/a.py':'from .b import convert as parse\ndef read(x):\n    return parse(x)\n','pkg/b.py':'def convert(x):\n    return str(x)\n'})
    test('包内相对导入别名',lambda:选路(calls,nodes,'read','')[0][0]['目标文件']=='pkg/b.py')
    写(d/'测试明细.json',cases)
    print('本地测试',sum(x['符合'] for x in cases),'/',len(cases))
    需(all(x['符合'] for x in cases),'有未通过案例')

def 验证(v,d):
    需(not v.提交 and not v.入口 and v.秒数上限==60,'复核、自检不接收制作参数')
    if v.操作=='自检':
        需(v.对象 is None,'自检无需传入对象')
        return 自检(d)
    需(v.对象 and re.fullmatch('制作[0-9]{14}[0-9a-f]{8}',v.对象),'无效作品编号')
    src=根/'作品'/v.对象
    需(src.resolve()==src and src.is_dir() and not any(f.is_symlink() for f in src.iterdir()),'作品路径不合规')
    if v.操作=='纠正编码':
        from 出片 import 纠正
        return 纠正(src,d)
    delivery=读(src/'交付.json')
    c=读(src/'时间轴.json')
    需(1<=c['总帧']<=1440 and 1<=len(c['镜头'])<=12,'非支持的时长或镜头')
    mp4=src/'成片.mp4'
    需(mp4.stat().st_size<100_000_000 and 摘要(mp4.read_bytes())==delivery['视频摘要'],'成片指纹不符')
    snap,data=载入(c['项目'],标识=c['快照'])
    r=研读(data,c['入口'])
    需(delivery['来源摘要']==r['快照摘要'] and c['提交']==r['提交'][:10] and c['路径']==r['路径'] and c['类型']==方案(r)['类型'],'资料关联异常')
    from 出片 import 检验
    结果=检验(src,d,r,c)
    需(结果['成片摘要']==delivery['视频摘要'],'解码后指纹变化')
    proof=读(src/'实验依据.json')
    需(摘要((src/'复算脚本.txt').read_bytes())==proof['脚本摘要'],'复算脚本不符')
    需(proof['脚本'] in ('方图实验.py','路径实验.py') and 摘要((程序/proof['脚本']).read_bytes())==proof['脚本摘要'],'自编演示版本变化')
    if c['类型']=='方图':
        from PIL import Image,ImageChops
        img=lambda key:Image.open(src/'素材'/(key+'.png')).convert('RGB')
        origin,fit,pad=map(img,('海湾','裁切','补边'))
        srcw,srch=origin.size
        size=pad.width
        需((srcw,srch)==(1200,600) and pad.size==fit.size==(480,480),'实验尺寸异常')
        border=(size-round(size*srch/srcw))//2
        box=((srcw-srch)//2,0,(srcw+srch)//2,srch)
        image=Image.new('RGB',pad.size,'#ffe7b2')
        image.paste(origin.resize((size,size-2*border),Image.Resampling.BICUBIC),(0,border))
        需(ImageChops.difference(image,pad).getbbox() is None,'补边像素不一致')
        需(ImageChops.difference(origin.resize(fit.size,Image.Resampling.BICUBIC,box=box),fit).getbbox() is None,'裁切像素不一致')
        写(d/'像素复算.json',{'原图':origin.size,'取景框':box,'补边':border,'逐像素匹配':True})
    写(d/'复核记录.json',{'作品':src.name,'快照':snap.name,'提交':r['提交'],'视频摘要':结果['成片摘要'],'技术通过':结果['通过'],'评分':None})
