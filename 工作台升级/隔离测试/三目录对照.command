#!/bin/zsh -f
set -eu
umask 077
r="${0:A:h:h}"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/工作台升级' && ! -L "$0" && "$#" == 0 ]] || exit 2
cd -P "$r/../改稿试制"
for n in 诊 诊记录 诊候选; do
  [[ -d "$r/$n" && ! -L "$r/$n" ]] || exit 2
done
rule='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$r'/诊") (subpath "'$r'/诊记录") (subpath "'$r'/诊候选") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
exec /usr/bin/sandbox-exec -p "$rule" /usr/bin/env -i HOME="$r/诊" TMPDIR="$r/诊" TMP="$r/诊" TEMP="$r/诊" XDG_CACHE_HOME="$r/诊" XDG_CONFIG_HOME="$r/诊" XDG_DATA_HOME="$r/诊" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 UV_THREADPOOL_SIZE=1 RAYON_NUM_THREADS=1 试制隔离=启用 "$r/../运行依赖/调度环境/bin/python" -I -B "$r/隔离测试/入口环境对照.py" 子进程
