#!/bin/zsh
set -eu
cd -P -- "${0:h}"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/教育教学' && ! -L 运行.command ]] || { echo "拒绝工作区重定向" >&2; exit 2; }
for d in 隔离缓存 隔离缓存/主目录 隔离缓存/临时 隔离缓存/缓存 程序 练习资料 验证记录 生产任务; do
  [[ -d "$d" && ! -L "$d" ]] || { echo "目录缺失或含链接" >&2; exit 2; }
done
[[ -f 程序/入口.py && ! -L 程序/入口.py ]] || exit 2
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/生产任务") (subpath "'$R'/验证记录") (subpath "'$R'/隔离缓存") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存/主目录" TMPDIR="$R/隔离缓存/临时" TMP="$R/隔离缓存/临时" TEMP="$R/隔离缓存/临时" XDG_CACHE_HOME="$R/隔离缓存/缓存" XDG_CONFIG_HOME="$R/隔离缓存/主目录" XDG_DATA_HOME="$R/隔离缓存/主目录" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 LANGSMITH_TRACING=false NO_PROXY=localhost,127.0.0.1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 教学隔离=启用 "$R/../../运行依赖/调度环境/bin/python" -B "$R/程序/入口.py" "$@"
