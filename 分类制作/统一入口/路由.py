"""旧诊断脚本始终预检，生产只能显式使用新入口。"""
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--预检" not in args and not any(x in ("-h", "--help") for x in args):
        args.insert(0, "--预检")
    os.execv("/bin/zsh", ["/bin/zsh", "-f", str(Path(__file__).resolve().with_name("运行.command")), *args])
