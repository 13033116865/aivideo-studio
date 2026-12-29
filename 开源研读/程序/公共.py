from pathlib import Path
import re, json, hashlib, os, datetime as dt, uuid

根=Path(__file__).resolve().parents[1]
程序=根/'程序'
稳定=根.parent/'代码库'
def 需(ok,why):
    if not ok: raise ValueError(why)
def 摘要(b):
    if not isinstance(b,bytes): b=json.dumps(b,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()
    return hashlib.sha256(b).hexdigest()
def 写(p,v):
    with p.open('x',encoding='utf8') as fp:
        fp.write(v if type(v)==str else json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def 读(p,cap=4_000_000):
    需(p.resolve()==p and p.is_file() and p.stat().st_size<=cap,'文件缺失、过大或路径为链接')
    return json.loads(p.read_text())
def 时间():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec='seconds')
def 新建(area,prefix):
    d=根/area/(prefix+dt.datetime.now().strftime('%Y%m%d%H%M%S')+uuid.uuid4().hex[:8])
    需(d==d.resolve() and d.parent.parent==根,'输出越界')
    d.mkdir()
    print('目录',d.relative_to(根),flush=True)
    return d
def 仓名(s):
    需(type(s)==str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',s) and '..' not in s and not s.endswith(('.git','.')),'只接受公开仓库 owner/repo')
    return s
def 版本(s):
    需(type(s)==str and re.fullmatch('[0-9a-f]{40}',s),'须用完整小写提交号')
    return s
def 路径(p):
    return type(p)==str and len(p)<=145 and all(re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,54}',x) and '..' not in x for x in p.split('/'))
def 地址(repo,sha,p):
    需(路径(p),'来源路径无效')
    return f'https://github.com/{仓名(repo)}/blob/{版本(sha)}/{p}'
