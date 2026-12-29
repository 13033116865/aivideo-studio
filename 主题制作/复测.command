#!/bin/zsh -f
set -eu
base="${0:A:h}"
[[ ! -L "$0" && "$base" == "${0:a:h}" && ! -L "$base/测试" && ! -L "$base/测试/复测.py" && ! -L "$base/暂存" ]] || exit 2
[[ $# -eq 0 ]] || { print -u2 -- '复测不接收生产参数'; exit 2; }
export TMPDIR="$base/暂存" TMP="$base/暂存" TEMP="$base/暂存"
exec "$base/../运行依赖/调度环境/bin/python" -I -B "$base/测试/复测.py"
