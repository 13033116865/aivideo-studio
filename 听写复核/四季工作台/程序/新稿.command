#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}/../.."
r="$PWD"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核' && ! -L "$0" ]] || exit 2
for d in 程序 实测记录 运行缓存 标注工具 标注记录 四季工作台 四季工作台/程序; do
  [[ -d "$d" && ! -L "$d" ]] || exit 2
done
case "${1:-}" in
  识别) w="(subpath \"$r/实测记录\") (subpath \"$r/运行缓存\")";;
  标注) w="(subpath \"$r/标注记录\")";;
  预检|核查) w="";;
  *) exit 2;;
esac
policy='(version 1)(allow default)(deny file-write*)(allow file-write* '$w' (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))'
c="$r/运行缓存"
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$c" TMPDIR="$c" TMP="$c" TEMP="$c" XDG_CACHE_HOME="$c" HF_HOME="$c" NUMBA_CACHE_DIR="$c" MPLCONFIGDIR="$c" TIKTOKEN_CACHE_DIR="$c" \
  HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 RAYON_NUM_THREADS=1 \
  LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin:/opt/homebrew/bin 离线分区=实测记录 \
  /Users/本机用户/Desktop/视频日记/运行环境/venv/bin/python -I -B "$r/四季工作台/程序/新稿.py" "$@"
