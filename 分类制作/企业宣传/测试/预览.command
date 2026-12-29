#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
[[ $# == 1 && "$1" == "--演练" && "$PWD" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/企业宣传' ]] || exit 2
R="$PWD"
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/复核") (subpath "'$R'/缓存") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/缓存/主目录" TMPDIR="$R/缓存/临时" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" XDG_CACHE_HOME="$R/缓存/工具" LANG=zh_CN.UTF-8 OPENBLAS_NUM_THREADS=1 LANGSMITH_TRACING=false "$R/../../运行依赖/调度环境/bin/python" -B "$R/测试/预览.py"
