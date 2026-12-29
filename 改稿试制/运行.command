#!/bin/zsh -f
set -eu
umask 077
r="${0:A:h}"
fail() { print -u2 -- '试制目录、参数或运行环境不符'; exit 2; }
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/改稿试制' && ! -L "$0" && "$#" == 0 ]] || fail
cd -P "$r"
for n in 程序 缓存 试制任务 运行记录 资料 测试; do
  [[ -d "$n" && ! -L "$n" ]] || fail
done
[[ -f 程序/入口.py && ! -L 程序/入口.py ]] || fail
rule='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$r'/缓存") (subpath "'$r'/运行记录") (subpath "'$r'/试制任务") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
exec /usr/bin/sandbox-exec -p "$rule" /usr/bin/env -i HOME="$r/缓存" TMPDIR="$r/缓存" TMP="$r/缓存" TEMP="$r/缓存" XDG_CACHE_HOME="$r/缓存" XDG_CONFIG_HOME="$r/缓存" XDG_DATA_HOME="$r/缓存" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 UV_THREADPOOL_SIZE=1 RAYON_NUM_THREADS=1 试制隔离=启用 "$r/../运行依赖/调度环境/bin/python" -I -B "$r/程序/入口.py"
