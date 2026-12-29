#!/bin/zsh -f
set -eu
base="${0:A:h}"
[[ ! -L "$0" && -f "$base/调度.py" && ! -L "$base/调度.py" ]] || { print -u2 -- '统一入口缺失或被重定向。'; exit 2; }
exec "$base/../../运行依赖/调度环境/bin/python" -B -I "$base/调度.py" "$@"
