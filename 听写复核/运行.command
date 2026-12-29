#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}"
r="$(pwd -P)"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核' && ! -L "$0" ]] || exit 2
for d in 程序 实测记录 隔离演练 运行缓存; do
  [[ -d "$d" && ! -L "$d" ]] || exit 2
done
v="/Users/本机用户/Desktop/视频日记/运行环境/venv/bin/python"
[[ -x "$v" && -x /usr/bin/sandbox-exec ]] || { echo '已有本机语音环境或沙盒不可用，停止' >&2; exit 2; }
area=实测记录
case "${1:-}" in 反例|核查反例) area=隔离演练 ;; esac
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$r'/'$area'") (subpath "'$r'/运行缓存") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))'
c="$r/运行缓存"
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$c" TMPDIR="$c" TMP="$c" TEMP="$c" XDG_CACHE_HOME="$c" HF_HOME="$c" NUMBA_CACHE_DIR="$c" MPLCONFIGDIR="$c" TIKTOKEN_CACHE_DIR="$c" \
  HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 RAYON_NUM_THREADS=1 \
  LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin:/opt/homebrew/bin 离线分区="$area" \
  "$v" -I -B "$r/程序/入口.py" "$@"
