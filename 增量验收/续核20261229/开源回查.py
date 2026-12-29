import sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
from 核验基础 import *
import ast,html
from collections import Counter
from PIL import Image
sys.path.insert(0,str(root/'主题制作'))
from 回执 import 核对
checks=read(D/'回归重计与入口实测.json')['本次预检']
def calls(doc):
    mods={k:ast.parse(x['文本']) for k,x in doc['文件'].items() if k.startswith(doc['包目录']+'/') and k.endswith('.py')}
    fc=(ast.FunctionDef,ast.AsyncFunctionDef)
    allcalls=sum(sum(isinstance(q,ast.Call) for q in ast.walk(t)) for t in mods.values())
    functions={}
    for fn,t in mods.items():
        for n in t.body:
            if isinstance(n,fc):functions[fn,n.name]=n
            if isinstance(n,ast.ClassDef):
                for m in n.body:
                    if isinstance(m,fc):functions[fn,n.name+'.'+m.name]=m
    found=[]
    for (fn,name),body in functions.items():
        todo=body.body[:]
        while todo:
            node=todo.pop()
            if isinstance(node,(*fc,ast.ClassDef,ast.Lambda)):continue
            if isinstance(node,ast.Call):
                c=ast.unparse(node.func)
                if re.fullmatch(r'[A-Za-z_]\w*(?:\.\w+){0,3}',c,re.ASCII):
                    found.append((fn,name,body.lineno,c,node.lineno))
            todo.extend(ast.iter_child_nodes(node))
    return mods,found,allcalls
def snapshots(ident):
    x={}
    for k in ['基准','']:
        base=O/'资料'/ident[k+'快照']
        data=read(base/'资料.json')
        h=raw(json.dumps(data,sort_keys=True,ensure_ascii=False).encode())
        assert h==path(base/'校验.txt').read_text().strip()==ident[k+'摘要' if k else '快照摘要']
        assert data['仓库']==ident['仓库'] and data['提交']==ident['提交']
        for f,t in data['文件'].items():
            assert raw(t['文本'].encode())==t['文本摘要']
            assert t['固定页']=='https://github.com/'+data['仓库']+'/blob/'+data['提交']+'/'+f
        x[k]=data
    assert x['']['模块清单']==x['基准']['模块清单']
    assert {f:v['文本'] for f,v in x['']['文件'].items()}=={f:v['文本'] for f,v in x['基准']['文件'].items()}
    return x
def base(key,ident):
    refs=snapshots(ident)
    f=films[key];u=read(f/'交付.json');z=read(f/'研究.json');tl=read(f/'时间轴.json')
    typ='基准' if key=='补边' else ''
    doc=refs[typ]
    assert u['快照']==ident[typ+'快照']==tl['快照'] and u['来源摘要']==z['快照摘要']==ident['基准摘要' if typ else '快照摘要']
    assert z['仓库']==doc['仓库']==tl['项目'] and z['提交']==doc['提交'] and z['提交'][:10]==tl['提交']
    assert ident['许可']==z['许可']==z['元数据']['license']==tl['许可'] and path(f/'许可全文.txt').read_text()==doc['文件']['LICENSE']['文本']
    mods,edges,allcalls=calls(doc)
    reported=[tuple(q[k] for k in ['文件','函数','定义行','调用','行']) for q in z['调用点']]
    assert set(mods)==set(z['模块']) and len(mods)==tl['模块']
    diff=[Counter(edges)-Counter(reported),Counter(reported)-Counter(edges)]
    assert not any(diff),[list(x.items())[:5] for x in diff]
    assert tl['路径']==z['路径'] and z['路径'][0]['函数']==ident['入口'] and [v['调用'] for v in z['路径']]==ident['调用']
    evidence={}
    for step in z['路径']:
        src=doc['文件'][step['文件']]['文本'].splitlines()
        for k in ('定义行','行'):evidence[step[k]]=src[step[k]-1].strip()
    test=read(f/'实验依据.json')
    assert digest(O/'程序'/test['脚本'])==test['脚本摘要']==digest(f/'复算脚本.txt')
    assert digest(f/'标准输出.txt')==test['标准输出摘要']
    out=path(f/'标准输出.txt').read_text().strip()
    assert out==read(f/'实截.log')['原文']==html.unescape(re.search('<pre>(.*?)</pre>',path(f/'运行输出.html').read_text(),re.S)[1])
    assert all(digest(f/'素材'/n)==h for n,h in test['素材'].items())
    if key=='研读':
        assert evidence[125]=='return load(stream, SafeLoader)' and evidence[81]=='return loader.get_single_data()'
        evidence[79]=src[78].strip()
        assert evidence[79]=='loader = Loader(stream)'
        assert out=='AST  /  '+z['提交'][:12]+'\nL125   safe_load  ->  load\nL81    load  ->  loader.get_single_data\nmodules = %d    call sites = %d'%(len(mods),len(edges))
    else:
        evidence[452]=src[451].strip();assert 'out.paste' in evidence[452]
    print(key,'AST',len(mods),len(edges),allcalls,evidence)
    return dict(作品=f.name,片用快照=u['快照'],片用摘要=u['来源摘要'],预检与基准=ident,两快照正文及文本摘要核合数=len(doc['文件']),许可全文摘要=digest(f/'许可全文.txt'),项目元数据=z['元数据'],包内抽样模块数=len(mods),全树调用节点数=allcalls,按本片统计口径调用点逐项匹配=len(edges),口径='包内样本模块顶层函数和直接类方法体，排除嵌套定义及 lambda，限一至四段可识别名称。按文件、函数、定义行、被调名和调用行计重核对。',分文件调用点=dict(Counter(t[0] for t in edges)),文件=z['路径'][0]['文件'],逐行证据=evidence,标准输出与实截原文=out,实验素材核对=test['素材'],视频摘要=digest(f/'成片.mp4'))
def yaml_doc():
    evidence=base('研读',checks[3]['依据'])
    f=films['研读'];op=R/'操作20261227013621bc5919f7'
    job=read(op/'任务.json');state=read(op/'状态.json');src=read(op/'来源定位.json')
    assert job['作品']==f.name and src['在线'] is False and job['摘要']==src['摘要']==evidence['片用摘要'] and job['入口']==src['指定入口']=='safe_load'
    assert digest(op/'研究.json')==digest(f/'研究.json')
    boot=read(L/'开工核查.json');done=read(L/'正式退出.json');logs=path(L/'正式标准输出.log').read_text().splitlines()
    assert path(L/'正式标准错误.log').stat().st_size==0 and done['退出码']==0 and done['时间']==state['时间']
    one,=[s.split(' ',1)[1] for s in logs if s.startswith('分发记录 ')]
    assert one=='主题制作/记录/分发2026122701362130c2d341.json'
    orig=read(one)
    assert orig['主题']==orig['线路']=='PyYAML' and orig['依据']==checks[3]['依据']==boot['预检']
    assert orig['下游退出码']==0 and orig['时间']==boot['时间'] and orig['状态']=='技术核对通过'
    native=核对('PyYAML','PyYAML',orig['依据'],logs)
    assert native==json.loads(logs[-1]) and all(orig[k]==v for k,v in native.items())
    assert native['SHA256']==evidence['视频摘要'] and native['帧数']==683
    assert not any(x['仓库']=='yaml/pyyaml' and x['交付'] for x in boot['调用前作品'])
    assert [p.parent for p in R.glob('操作*/任务.json') if read(p).get('作品')==f.name]==[op]
    links=[L/'开工核查.json',L/'正式退出.json',L/'正式标准输出.log',L/'正式标准错误.log',P(one),op/'任务.json',op/'来源定位.json',op/'状态.json',op/'研究.json',f/'研究.json',f/'交付.json',f/'验收/技术质检.json']
    evidence.update(原件摘要={str(t):digest(t) for t in links},正式分发=one,开工=boot['时间'],终止=done,唯一制作操作=str(op),原状态=state,原入口回执重核=native)
    return evidence
def pillow_doc():
    evidence=base('补边',checks[2]['依据'])
    f=films['补边'];orig=V/'制作2026122701261666e94b9d'
    fail=R/'操作20261227012616c0416b8b';corr=R/'操作2026122701304011b75327';rev=R/'操作2026122701310387e14b17'
    before=read(orig/'验收/技术质检.json');link=read(corr/'任务.json')
    assert read(fail/'任务.json')['作品']==orig.name and not read(fail/'状态.json')['完成'] and not (orig/'交付.json').exists()
    assert [k for k,v in before['检查'].items() if not v]==['流与编码'] and before['成片摘要']==digest(orig/'成片.mp4')
    assert link==read(f/'返工依据.json') and link['来源']==orig.name and link['作品']==f.name
    assert read(corr/'状态.json')['完成'] and read(corr/'状态.json')['操作']=='纠正编码'
    assert read(rev/'复核记录.json')['视频摘要']==evidence['视频摘要'] and read(rev/'状态.json')['完成']
    assert digest(fail/'研究.json')==digest(f/'研究.json')
    names='研究.json 脚本.json 实验依据.json 研读报告.md 许可全文.txt 复算脚本.txt 实截.log 运行输出.html 标准输出.txt 时间轴.json 旁白.wav 字幕.json 字幕.srt 版面.json 渲染.log 画面.mp4'.split()+['素材/'+x.name for x in (f/'素材').iterdir()]
    assert all(digest(f/n)==digest(orig/n) for n in names)
    for m in (orig/'成片.mp4',f/'画面.mp4'):
        hh=sp.check_output(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file','-i',str(m),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
        assert hh==link['视频流']
    def im(name):return Image.open(f/'素材'/(name+'.png')).convert('RGB')
    src,cut,scaled,pad=map(im,['海湾','裁切','缩放','补边'])
    assert src.size==(1200,600) and cut.size==pad.size==(480,480) and scaled.size==(480,240)
    assert cut.tobytes()==src.resize((480,480),Image.Resampling.BICUBIC,box=(300,0,900,600)).tobytes()
    assert scaled.tobytes()==src.resize((480,240),Image.Resampling.BICUBIC).tobytes()==pad.crop((0,120,480,360)).tobytes()
    for y in (0,360):assert pad.crop((0,y,480,y+120)).tobytes()==bytes.fromhex('ffe7b2')*(480*120)
    evidence.update(原制作=str(fail),退回=read(fail/'状态.json'),纠正=str(corr),复核=str(rev),返工链=link,原样复用文件数=len(names),像素复算='裁切 x∈[300,900)，缩小 480×240，上下各120像素为 #ffe7b2，核对 RGB 字节相同',历史测试模拟关联=True)
    return evidence
if __name__=='__main__':
    for k,fun in [('研读',yaml_doc),('补边',pillow_doc)]:
        if k in sys.argv:
            ev=fun();write(k+'来源证据.json',ev);print(k,'交付',ev['视频摘要'])
