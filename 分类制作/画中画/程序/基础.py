import sys,os,json,re,hashlib,uuid,math,shutil,time,datetime,subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageStat, ImageChops
根=Path(__file__).resolve().parents[1]
稳定=根.parents[1]/'代码库'
sys.path.append(str(稳定))
import 工作室 as 图库
import 生产角色 as 原
import 成片检查 as 检
from 生产角色 import 执行,写,时间
from 工作室 import 私用,指纹,摘要
记录=根/'运行记录'
任务区=根/'生产任务'
上限=1152
示例题='影子为什么会变长'
ff=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-filter_threads','2','-filter_complex_threads','2','-n']
def 需(ok,msg):
    if not ok:raise ValueError(msg)
def 规(p,base=根):
    p=Path(p)
    需(p.is_absolute() and p.is_relative_to(base) and p.resolve()==p and not p.is_symlink() and (not p.exists() or p.is_dir() or (p.is_file() and p.stat().st_nlink==1)),'拒绝越界、链接或特殊文件')
    return p
def 读(p):
    def 唯一(pairs):
        需(len(pairs)==len(dict(pairs)),'重复字段')
        return dict(pairs)
    需(规(p).is_file() and p.stat().st_size<=1500000,'缺少文件或清单超限')
    return json.loads(p.read_text('utf8'),object_pairs_hook=唯一,parse_constant=lambda x:需(False,'非有限数字'))
def 本地(b,n):
    需(type(n)==str and 0<len(n)<180 and not Path(n).is_absolute() and not any(x in ('','..','.') for x in n.split('/')) and not re.search(r'[\\:\x00-\x1f]',n),'仅可提供本目录内相对路径')
    p=规(b/n,b)
    需(p.is_file(),'缺文件 '+n)
    return p
def 版本表():
    own=[根/'运行.command',*(根/'程序').rglob('*.py'),*(根/'程序').rglob('*.jsx'),*(根/'程序').rglob('*.cjs')]
    upstream=[*稳定.glob('*.py'),*稳定.glob('技能库/*/SKILL.md'),稳定/'制作引擎/package-lock.json']
    return {str(f.relative_to(根.parents[1])):指纹(f) for f in sorted(own+upstream)}
def 探测(p):
    return json.loads(执行(['ffprobe','-v','error','-protocol_whitelist','file','-f','mov' if p.suffix=='.mp4' else 'wav','-show_streams','-show_format','-of','json',p],超时=15))
def 片源(p):
    return ['-protocol_whitelist','file','-f','mov' if p.suffix=='.mp4' else 'wav','-threads','2','-i',p]
def 唯一目录(b,名):
    p=规(b/(名+uuid.uuid4().hex));p.mkdir();return p
