#!/bin/zsh -f
set -eu
cd -P -- "$(dirname -- "$0")"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/目录兼容验证' && ! -L "$0" ]] || exit 2
for d in 程序 暂存 记录; do [[ -d "$d" && ! -L "$d" ]] || exit 2; done
net=''
if [[ "$#" == 1 && "$1" == '公开研读' ]]; then
  net='(allow network-outbound (remote ip "localhost:7897"))'
elif [[ "$#" != 1 || "$1" != '离线复测' ]]; then
  print -u2 -- '仅接受一个动作，公开研读或离线复测。'
  exit 2
fi
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/记录") (subpath "'$R'/暂存") (literal "/dev/null") (literal "/dev/tty"))(deny network*)'$net
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/暂存" TMPDIR="$R/暂存" TMP="$R/暂存" TEMP="$R/暂存" PATH="/usr/bin:/bin" LANG="zh_CN.UTF-8" "$R/../运行依赖/调度环境/bin/python" -I -B "$R/程序/入口.py" "$@"
