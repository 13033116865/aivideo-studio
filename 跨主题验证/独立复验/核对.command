#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/跨主题验证' && ! -L 运行记录 && ! -L 生产任务 && ! -L 独立复验 ]] || exit 2
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/运行记录") (subpath "'$R'/隔离缓存") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存/主目录" TMPDIR="$R/隔离缓存/临时" XDG_CACHE_HOME="$R/隔离缓存/工具" PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 "$R/../运行依赖/调度环境/bin/python" -B "$R/独立复验/核对产物.py" "$@"
