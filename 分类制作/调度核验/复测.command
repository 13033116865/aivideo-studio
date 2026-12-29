#!/bin/zsh -f
set -eu
(( $# == 0 )) || { print -u2 -- '复测不接受生产参数。'; exit 2; }
base="${0:A:h}"
[[ ! -L "$0" && -f "$base/复测.py" && ! -L "$base/复测.py" && ! -L "$base/暂存" && ! -L "$base/记录" ]] || exit 2
mkdir -p "$base/暂存" "$base/记录"
export TMPDIR="$base/暂存" TEMP="$base/暂存" TMP="$base/暂存"
exec "$base/../../运行依赖/调度环境/bin/python" -B -I "$base/复测.py"
