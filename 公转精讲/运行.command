#!/bin/zsh
set -eu
cd -P -- "$(dirname -- "$0")"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/公转精讲' ]] || exit 2
for d in 程序 依据 音轨 试镜 记录 成片 缓存 缓存/主目录 缓存/临时; do
 [[ -d "$d" && ! -L "$d" ]] || exit 2
done
policy='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))(deny file-write*)(allow file-write* (subpath "'$R'") (literal "/dev/null") (literal "/dev/tty"))'
case "$1" in
  核算|配音) file=编导.py ;;
  试镜|制作|查验|监测) file=控制.py ;;
  *) exit 2 ;;
esac
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/缓存/主目录" TMPDIR="$R/缓存/临时/" TMP="$R/缓存/临时/" TEMP="$R/缓存/临时/" XDG_CACHE_HOME="$R/缓存" PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 公转隔离=启用 "$R/../运行依赖/调度环境/bin/python" -B -u "$R/程序/$file" "$@"
