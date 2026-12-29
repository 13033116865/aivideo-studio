"""本人本机的本批证据实验。无发布、评价写入、候选安装、渲染或执行用户脚本的子命令。"""
from pathlib import Path
import argparse,sys,fcntl,json
sys.path.insert(0,str(Path(__file__).resolve().parent))

def 入口():
    p=argparse.ArgumentParser(prog="zsh 运行.command",description="五类六专题的冻结定位候选，仅供本人私用。写入只追加本目录的历史批次。",allow_abbrev=False)
    子=p.add_subparsers(dest="操作",required=True)
    for 动,说明 in [("检查","只读校验基线和当前证据，并在内存试算"),("基线","用原程序重测旧版，追加一个副本"),
            ("重建","回放固定测试集，追加待审批次"),("核对","核对当前证据、程序及指定批次"),
            ("回溯","查看封存的原件摘要、失败和历史对照"),("撤销","从指定待审批次派生无建议快照"),
            ("复验","基于既有批次重新运行，生成独立审议快照"),("测试","实跑旧基线、候选、退化对照、撤销和复验，追加测试报告")]:
        命=子.add_parser(动,help=说明,allow_abbrev=False)
        if 动 in ("核对","撤销","复验","回溯"):命.add_argument("批次")
        if 动=="回溯":命.add_argument("任务",help="完整编号或至少七位前缀")
    a=p.parse_args()
    import 批次 as 工
    from 旧版 import 基线
    with 工.文件(工.本区/"运行.command").open("rb") as 锁:
        fcntl.flock(锁,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.操作=="基线":
            工.旧报告()
            基线()
        elif a.操作=="检查":
            报=工.旧报告()
            案=工.统一核验()
            工.核对照(报,案)
            试,正,负=工.运行对照(案)
            工.判定候选(正,负)
            print(json.dumps({"旧版原生":报["原生扫描"],"当前":工.统计(案),"候选":正,"退化对照":负,
                "历史配对":len(工.配对(案,试)),"建议":len(工.经验(案,试)),"写入":False},ensure_ascii=False,indent=2))
        elif a.操作=="核对":工.核查(a.批次)
        elif a.操作=="回溯":工.回溯(a.批次,a.任务)
        elif a.操作=="重建":工.制作("重建")
        elif a.操作=="测试":
            from 自动测试 import 执行
            执行()
        else:工.制作(a.操作,a.批次)

if __name__=="__main__":
    try:入口()
    except KeyboardInterrupt:
        print("中止。无批次.json 的新目录不采信，可原命令重试。",file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print("拒绝",type(e).__name__,str(e)[:640],file=sys.stderr)
        sys.exit(1)
