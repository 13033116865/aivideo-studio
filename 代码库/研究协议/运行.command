#!/bin/zsh -f
set -eu
base="${0:A:h}"
[[ ! -L "$0" && "$base" = "${0:a:h}" && ! -L "$base/入口.py" && ! -L "$base/协议.py" ]] || {
    print -u2 -- '拒绝重定向入口。'
    exit 2
}
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
export NO_PROXY='*' no_proxy='*'
exec "$base/../../运行依赖/调度环境/bin/python" -I -B "$base/入口.py" "$@"
