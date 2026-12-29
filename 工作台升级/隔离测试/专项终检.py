"""在所有服务关闭后运行，仅从本轮结果读证。"""
from pathlib import Path
from datetime import datetime
import re,sys,json,subprocess,socket,hashlib,os
import sys as _sys; _sys.path.insert(0,str(Path(__file__).resolve().parent))
from 新稿交付复核 import check
from 证据 import HOME,ROOT,MAN
assert sys.flags.optimize==0
def read(*a):
    return subprocess.check_output(a,cwd=HOME,text=True,env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).strip()
def verify():
    ret={'终检时间':datetime.now().astimezone().isoformat(timespec='seconds')}
    ret['试制']=check()
    ret['保护核查']=read(sys.executable,'-I','-B','隔离测试/续验原件.py').splitlines()
    ret['旧清单对照']=subprocess.run([sys.executable,'-I','-B','隔离测试/核对原件.py','对照'],text=True,capture_output=True,cwd=HOME).stdout.strip()
    ret['稳定提交']=read('git','--no-optional-locks','-C',str(ROOT/'代码库'),'rev-parse','HEAD')
    ret['代码库状态']=read('git','--no-optional-locks','-C',str(ROOT/'代码库'),'-c','core.quotepath=false','status','--short')
    assert ret['稳定提交']=='4bb1abcafb830aaf55acab6aed01d60cb37fcf98'
    ret['个人草稿文件数']=len(list((HOME/'个人草稿').iterdir()))
    assert ret['个人草稿文件数']==0
    paths=[HOME/'使用说明.md',HOME/'说明/接口与限制.md',HOME/'说明/测试报告.md']
    ret['链接总数']=0
    for file in paths:
        for link in re.findall(r'\]\(([^)]+)\)',file.read_text()):
            assert (file.parent/link).exists(),link
            ret['链接总数']+=1
    ret['回放编号']=sys.argv[1]
    assert re.fullmatch('浏览器实测[a-zA-Z0-9]{6}',sys.argv[1])
    ret['已停止端口']=[]
    for code in ['浏览器实测647007',sys.argv[1]]:
        repo=HOME/'验证记录'/code
        logs=(repo/'服务日志.txt').read_text()
        assert '已停止工作台' in logs and '原监听端口关闭' in logs
        run=(repo/'运行日志.txt').read_text()
        if code=='浏览器实测647007':
            assert '通过 Chrome 真实鼠标事件' in run and '通过 并发重复提交被拦截' in run
            ret['点击轮中断']=[l for l in run.splitlines() if l.startswith('失败 ')]
        else:
            assert '通过 页面外部请求与脚本异常均为零' in run and '通过 回看原片' in run and '通过 按新版时码跳播' in run
        assert logs.count('单路出样')==int(code=='浏览器实测647007')
        port=int(re.search('127.0.0.1:([0-9]+)',logs)[1])
        with socket.socket() as sock:assert sock.connect_ex(('127.0.0.1',port))!=0
        ret['已停止端口'].append(port)
    ret['试制目录新增成片标识']=sorted(p.name for p in (ROOT/'改稿试制/试制任务').glob('任务*') if (p/'交付.json').is_file())
    ret['程序和页面摘要']={str(p.relative_to(HOME)):hashlib.sha256(p.read_bytes()).hexdigest() for name in ['程序','界面'] for p in sorted((HOME/name).iterdir()) if p.is_file()}
    print(json.dumps(ret,ensure_ascii=False,indent=2))
if __name__=='__main__':verify()
