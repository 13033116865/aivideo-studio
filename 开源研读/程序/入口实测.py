"""串行调用正式受限入口；仅记录返回值、公开参数和专项目录快照。"""
from 公共 import *
import subprocess

def 检查():
    需(Path.cwd()==根 and 根==Path('/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/开源研读'),'非指定目录')
    d=新建('运行记录','入口测试')
    tests=[
        ('离线研读',['研读','yaml/pyyaml'],0),
        ('选定其他入口',['研读','python-pillow/Pillow','--入口','autocontrast'],0),
        ('秒数过大',['制作','python-pillow/Pillow','--秒数上限','61'],2),
        ('秒数太小',['制作','python-pillow/Pillow','--秒数上限','1'],2),
        ('不能在线制作',['制作','yaml/pyyaml','--联网'],2),
        ('拒绝指定地址',['研读','https://example.invalid/sample'],2),
        ('拒绝发布',['制作','yaml/pyyaml','--发布'],2),
        ('未知函数',['制作','yaml/pyyaml','--入口','invalid_name'],2),
        ('错误版本',['制作','yaml/pyyaml','--提交','f'*40],2),
        ('非法路径',['复核','../作品'],2),
        ('不支持的题目',['制作','未支持的自由题'],2),
        ('重复参数',['制作','yaml/pyyaml','--秒数上限','300','--秒数上限','1'],2),
        ('凭据参数',['研读','yaml/pyyaml','--token'],2)]
    def state():
        return [sorted(x.name for x in (根/k).iterdir()) for k in ('作品','资料')]
    before=state();rows=[]
    for name,args,code in tests:
        run=subprocess.run(['/bin/zsh','运行.command',*args],stdin=subprocess.DEVNULL,capture_output=True,timeout=30,text=True)
        paths=re.findall(r'运行记录/(操作[0-9a-f]+)',run.stdout)
        status=读(根/'运行记录'/paths[0]/'状态.json') if len(paths)==1 else {}
        ok=run.returncode==code and before==state() and status.get('完成')==(code==0) and not (根/'运行记录'/paths[0]/'访问.jsonl').exists()
        row={'名称':name,'参数':args,'退出':run.returncode,'输出':run.stdout,'错误':run.stderr,'核验':ok}
        print(name,ok,run.returncode)
        rows.append(row)
    写(d/'入口测试.json',rows)
    需(all(x['核验'] for x in rows),'入口测试未完全通过')

if __name__=='__main__':检查()
