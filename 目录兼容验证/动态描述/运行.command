#!/bin/zsh -f
set -eu
[[ $# -eq 0 && ! -L "$0" ]] || { print -u2 -- '仅供固定快照离线复测，不接受参数或链接。'; exit 2; }
cd -P -- "$(dirname -- "$0")"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/目录兼容验证/动态描述' ]] || exit 2
for d in 程序 记录 暂存; do [[ -d "$d" && ! -L "$d" ]] || exit 2; done
policy='(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "'$R'/记录") (subpath "'$R'/暂存") (literal "/dev/null") (literal "/dev/tty"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/暂存" TMPDIR="$R/暂存" TMP="$R/暂存" TEMP="$R/暂存" PATH="/usr/bin:/bin" LANG=zh_CN.UTF-8 "$R/../../运行依赖/调度环境/bin/python" -I -B "$R/程序/离线复测.py"
