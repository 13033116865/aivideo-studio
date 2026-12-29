#!/bin/zsh -f
set -eu
base="${0:A:h}"
[[ ! -L "$0" && "$base" == "${0:a:h}" && ! -L "$base/入口.py" && ! -L "$base/回执.py" ]] || { print -u2 -- '拒绝入口重定向'; exit 2; }
exec "$base/../运行依赖/调度环境/bin/python" -I -B "$base/入口.py" "$@"
