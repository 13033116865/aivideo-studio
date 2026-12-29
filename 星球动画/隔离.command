#!/bin/zsh
set -eu
cd -P -- "$(dirname -- "$0")"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/星球动画' ]] || exit 2
for d in 程序 测试数据 制作任务 技术验证 运行记录 隔离缓存 隔离缓存/主目录 隔离缓存/临时; do
  [[ -d "$d" && ! -L "$d" ]] || exit 2
done
policy='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))(deny file-write*)(allow file-write* (subpath "'$R'/制作任务") (subpath "'$R'/技术验证") (subpath "'$R'/运行记录") (subpath "'$R'/隔离缓存") (literal "/dev/null") (literal "/dev/tty"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存/主目录" TMPDIR="$R/隔离缓存/临时/" TMP="$R/隔离缓存/临时/" TEMP="$R/隔离缓存/临时/" XDG_CACHE_HOME="$R/隔离缓存" PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 星球隔离=启用 "$R/../运行依赖/调度环境/bin/python" -B "$R/程序/入口.py" "$@"
