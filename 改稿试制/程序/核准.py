"""四季私用试制的输入合同与固化证据。"""
from pathlib import Path
import os,sys,stat,json,time,hashlib,re,math,shutil,subprocess,signal,uuid,fcntl
from datetime import datetime
from PIL import Image,ImageFont
from importlib.metadata import version
根=Path(__file__).resolve().parents[1]
项目=根.parent
源任务='任务e0c840c685374abeb99e084be25d79b3'
源=项目/'跨主题验证/生产任务'/源任务
原片=源/'10号视频剪辑师第1次'
批='批次202612270036487df03a478db1'
库=项目/'代码库'
节点=库/'制作引擎/node_modules'
缓存=根/'缓存'
记录=根/'运行记录'
产出=根/'试制任务'
上限=900*1024**2
开始=time.monotonic()
class 停止(Exception):pass
def 需(x,msg='输入格式不符'):
    if not x:raise 停止(msg)
def 现在():return datetime.now().astimezone().isoformat(timespec='seconds')
def 时限():
    sec=780-(time.monotonic()-开始)
    需(sec>1,'试制超时，请检查本机负载后重试')
    return sec
def 正规(p,base=根):
    需(p.is_relative_to(base) and '..' not in p.parts and p.resolve()==p and not p.is_symlink(),'路径校验未通过')
    if p.exists():
        st=p.lstat()
        需(stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink==1),'文件类型或链接不符')
    return p
def 指纹(p):
    with 正规(p,项目).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def 摘要(obj):return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def 独键(items):
    需(len(items)==len(dict(items)),'禁止重复字段')
    return dict(items)
def 解析(data):
    try:return json.loads(data.decode('utf8'),object_pairs_hook=独键,parse_constant=lambda s:需(False,'数字无效'))
    except (ValueError,UnicodeError,RecursionError):raise 停止('仅接受一个有效的 UTF-8 JSON 对象')
def 读(p):return 解析(正规(p,项目).read_bytes())
def 写(p,obj,替换=False):
    正规(p)
    需(替换 or not p.exists(),'已存在同名文件，停止覆盖')
    t=p.with_name('暂存'+uuid.uuid4().hex)
    with t.open('x') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(t,p)
def 占用():
    total=0
    for d,ds,fs in os.walk(根):
        for name in ds+fs:
            try:
                st=(Path(d)/name).lstat()
                total+=max(st.st_blocks*512,st.st_size)
            except FileNotFoundError:pass
    return total
def 预算(used,free,reserve):
    需(used+reserve<上限 and free>=reserve+2*1024**3,'试制空间预算不足，请保留原件并检查磁盘')
def 原件():
    f=根/'资料/原件锁.json'
    需(指纹(f)=='a387f168ffa685fdf334644bc288eca6f4615cf3d08c601dd4bb83e0db311f09','核准清单已变化')
    lock=读(f)
    需(len(lock)==21 and all(指纹(项目/k)==h for k,h in lock.items()),'四季原件、依赖或授权已变化')
    q=读(项目/'质量评测/正式记录'/批/'四季/结果.json')
    a=读(源/'交付.json');t=读(源/'任务.json');m=读(源/'06号素材管理第1次/素材.json')
    需(q['技术通过'] is True and q['模拟'] is False and a['质检']['通过'] and all(a['质检']['检查'].values()),'原版未通过技术检查')
    需(t['用途']=='本人私用非商业评估' and t['费用上限元']==0 and not t['联网'] and not t['发布'] and
       not m['外发'] and not m['发布'] and m['音乐'] is None and '私用非商业评估' in m['授权'],'原版不满足私用授权')
    binding=[源任务,a['版本'],q['成片摘要'],批]
    需(binding==[q['原证据']['任务'],q['原证据']['生产版本'],指纹(原片/'成片.mp4'),q['批次']],'原始版本不一致')
    c=读(原片/'时间轴.json')
    稿=[[m['口播'],m['字幕']['text']] for m in c['镜头']]
    需(稿==[[m['口播'],m['字幕']] for m in 读(源/'04号编剧第1次/脚本.json')['句子']],'原稿与原版不一致')
    return binding,稿,c
def 版本():
    paths=[根/'运行.command',根/'资料/原件锁.json',*sorted((根/'程序').glob('*.*'))]
    return {'程序':{str(p.relative_to(根)):指纹(p) for p in paths},'Python':sys.version.split()[0],
        'Pillow':version('Pillow'),'NumPy':version('numpy'),'Remotion':读(节点/'remotion/package.json')['version'],
        'Node':subprocess.check_output(['node','--version'],timeout=5).decode().strip(),
        'FFmpeg':subprocess.check_output(['ffmpeg','-version'],timeout=5).decode().splitlines()[0],
        '系统':os.uname().release,'基线':'4bb1abc','协议':1}
def 净(s):return re.sub('[^一-鿿0-9]','',s)
def 验稿(p,binding,旧):
    需(type(p) is dict and set(p)==set('id film rev binding approved version lines'.split()),'必须只提交约定的七个字段')
    需(p['film']=='e0c840c6' and type(p['id']) is str and (p['id']==p['film'] or re.fullmatch('d[0-9a-f]{16}',p['id'])),'仅支持四季和有效的草稿编号')
    需(p['binding']==binding,'原片版本绑定不符')
    需(type(p['approved']) is int and 3<=p['approved']<=4,'请先完成研究、脚本与分镜复核')
    需(type(p['version']) is int and type(p['rev']) is int and 1<=p['version']<=100 and p['version']<=p['rev']<=800,'脚本版本或草稿修订号无效')
    lines=p['lines']
    需(type(lines) is list and len(lines)==10,'四季必须提供十组口播和字幕')
    font=ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',54)
    for i,pair in enumerate(lines,1):
        需(type(pair) is list and len(pair)==2,'每镜必须是口播、字幕两项')
        for j,s in enumerate(pair):
            需(type(s) is str and 0<len(s)<=(40,30)[j] and s==s.strip(),f'第{i}镜文案为空、带首尾空白或超长')
            需(re.fullmatch(r'[一-鿿0-9 ，。！？、；：°·“”《》（）,.!?%％]+',s) and len(re.findall('[一-鿿]',s))>=3,f'第{i}镜仅允许单行中文、常用标点和简短数字')
            需(not re.search(r'手机号|电话|账号|密码|密钥|令牌|验证码|银行卡|微信号|身份证|住址|联系方式|邮箱|网址|加微信|私钥|密文|家庭地址',s)
               and not re.search(r'\d{5}|[零〇一二三四五六七八九]{7}',净(s)),f'第{i}镜可能有敏感内容，已停止')
        需(font.getlength(pair[1])+len(pair[1])<=1680,f'第{i}镜字幕超出安全宽度')
    需(sum(len(x[0]) for x in lines)<=260,'全稿口播超过二百六十字')
    changed=[i+1 for i,(a,b) in enumerate(zip(旧,lines)) if list(map(净,a))!=list(map(净,b))]
    需(changed,'与定版相比没有实质改动')
    return changed
def 版本检查(p,原):
    if 原 is None:return
    需(p['version']>=原['版本'] and p['rev']>=原['修订'],'草稿已过期，请刷新当前版本')
    if p['version']==原['版本']:
        需(摘要(p['lines'])==原['正文摘要'],'同一版本不能替换正文，请另存脚本')
        需(p['rev']!=原['修订'] or p['approved']==原['复核'],'同一修订号的复核状态不符')
    else:需(p['rev']>原['修订'],'新脚本须使用新的修订号')
def 工作台核对(p):
    # 仅核对命中的升级工作台个人项目。隔离联调不接收任何浏览器指定的路径。
    state=项目/'工作台升级/个人草稿/项目状态.json'
    if not state.exists() and not state.is_symlink():return
    需(正规(state,项目).stat().st_size<=8*1024**2,'工作台状态过大')
    obj=读(state)
    需(obj.get('format')==1 and isinstance(obj.get('items'),dict),'工作台状态不符')
    cur=obj['items'].get(p['id'])
    if cur is None:return
    需(len(cur['versions'])==p['version'] and cur['versions'][-1]['lines']==p['lines'] and
        all(cur[k]==p[k] and type(cur[k])==type(p[k]) for k in ('rev','approved','film','id','binding')),'当前工作台草稿不符，请刷新后再试')
