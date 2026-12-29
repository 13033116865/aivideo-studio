#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室' && ! -L 知识库 && ! -L 产出视频 ]] || exit 2
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/知识库/历史版本") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/知识库" TMPDIR="$R/知识库" LANG=zh_CN.UTF-8 PATH="/usr/bin:/bin:/usr/sbin:/sbin" "$R/运行依赖/调度环境/bin/python" -B "$R/知识库/重建.py" "$@"
