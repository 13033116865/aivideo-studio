"""仅供验收。执行未改动的真实调度器，在内核替换进程前截停生产。"""
import json
from pathlib import Path
import runpy
import sys

根 = Path(__file__).resolve().parents[2]
入口 = 根 / "分类制作/统一入口/调度.py"
可核验 = [
    ["/bin/zsh", "-f", str(根 / "分类制作/教育教学/校验.command")],
    ["/bin/zsh", "-f", str(根 / "分类制作/画中画/校验.command")],
    ["/bin/zsh", "-f", str(根 / "分类制作/企业宣传/运行.command"), "--仅校验"],
]
调用 = []


class 已截停(BaseException):
    pass


def 守卫(event, args):
    if event == "subprocess.Popen":
        cmd = args[1]
        if args[0] != "/bin/zsh" or not any(cmd[:len(a)] == a for a in 可核验):
            raise PermissionError("验收中禁止启动其他命令")
        调用.append(cmd)
    if event == "os.exec":
        raise 已截停(args[0], args[1])
    if event in ("os.system", "os.posix_spawn", "os.spawn", "socket.connect"):
        raise PermissionError("禁止其他形式的分发")


if __name__ == "__main__":
    sys.addaudithook(守卫)
    sys.argv[0] = str(入口)
    try:
        runpy.run_path(str(入口), run_name="__main__")
    except 已截停 as e:
        print(json.dumps({"核验": 调用, "可执行文件": e.args[0], "最终参数": e.args[1]}, ensure_ascii=False))
    else:
        sys.exit("未到生产分发边界")
