"""只处理本项目覆盖的 PEP 621 子集。动态声明是一种来源状态，不替代字段值。"""
import re
import tomllib
from 公共 import 需
import 解析 as 原


def 声明行(t, k):
    # 在实际 [project] 表中定位。通过单键改名后用 tomllib 复解析排除注释、示例和其他表的同名键。
    候选=[]
    for i, line in enumerate(t.splitlines(keepends=True), 1):
        if re.match(r'^[ \t]*'+re.escape(k)+r'[ \t]*=',line):
            lines=t.splitlines(keepends=True)
            lines[i-1]=line.replace(k,'_candidate_field_',1)
            try:
                p=tomllib.loads(''.join(lines)).get('project',{})
            except tomllib.TOMLDecodeError:
                continue
            if k not in p and '_candidate_field_' in p:
                候选.append(i)
    需(len(候选)==1,'不能唯一定位 [project] 声明 '+k)
    return 候选[0]


def 核查(files, lic, lp):
    t=files.get('pyproject.toml','')
    表=tomllib.loads(t)
    dyn=[]
    if 'project' in 表:
        p=表['project']
        需(type(p) is dict and p,'空或错误的 project 声明')
        dyn=p.get('dynamic',[])
        需(type(dyn) is list and all(type(x) is str and x in ('description','version') for x in dyn),
          'dynamic 须为数组，本候选只处理 description 和 version')
        需(len(set(dyn))==len(dyn),'dynamic 中有重复声明')
        需(not set(dyn).intersection(p),'同一字段同时声明静态值和动态来源')
        for k in ('name','license','requires-python','description','version'):
            需(k in p or k in dyn,'缺少字段或动态声明 '+k)
        if 'license-files' in p:
            需(p['license-files']==[lp],'许可文件声明与实际许可不一致或不在本候选范围内')
        if isinstance(p['license'],dict):
            需(set(p['license'])=={'text'},'许可声明表只接受唯一 text')
        if 'version' in p:
            需(type(p['version']) is str and p['version']!='动态版本（未执行构建）','静态版本来源无效')
    else:
        需('setup.py' in files,'缺少项目声明和静态 setup.py')
    mp,pr,lines=原.元数据(files)
    需(pr.get('license')==lic,'许可证正文与声明不一致')
    name=pr.get('name')
    需(type(name) is str and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,48}',name),'项目名称缺失或格式不符')
    req=pr.get('requires-python')
    需(type(req) is str and re.fullmatch(r'[0-9.<>!=~,* +\-]{1,60}',req) and re.search('[0-9]',req),'Python 版本约束缺失或无效')
    version=pr.get('version')
    if 'version' in dyn:
        需(version=='动态版本（未执行构建）','动态版本状态异常')
    else:
        需(type(version) is str and re.fullmatch(r'[0-9A-Za-z_.!+\-]{1,45}',version)
          and re.search('[0-9]',version),'缺少有效静态版本或动态声明')
    if mp=='pyproject.toml':
        for k in lines:
            lines[k]=声明行(t,k)
    if 'description' in dyn:
        pr['description']=None
        lines['dynamic']=声明行(t,'dynamic')
        pr['描述状态']='动态描述未求值'
        pr['动态字段']=dyn
    else:
        desc=pr.get('description')
        需(type(desc) is str and desc.strip() and len(desc)<=500 and not re.search(r'[\r\n]',desc)
          and len(desc.splitlines())==1,'缺少有效静态描述或动态声明')
    return mp,pr,lines
