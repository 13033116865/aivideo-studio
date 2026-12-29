"""核实当前定版的工作台出样、复播及版本绑定。"""
from 复核 import 片单,核验,json
def 检查():
    x=核验('四季改稿',片单()['四季改稿'])
    return dict(片名=x['title'],帧数=x['frames'],镜数=len(x['shots']),通过项=len(x['checks']),
                成片摘要=x['hashes']['video'],工作台=x['binding'])
if __name__=='__main__':print(json.dumps(检查(),ensure_ascii=False,indent=2))
