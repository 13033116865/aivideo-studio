#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}/.."
r="$PWD"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核/新片双片' && ! -L 程序 && ! -L 临时 && ! -L 听写记录 && ! -L 测试记录 ]] || exit 2
c="$r/临时"
case "$1" in
  盲听) p="双片";;
  整理|核查) p="对照";;
  *) exit 2;;
esac
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$r'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$c" CFFIXED_USER_HOME="$c" TMPDIR="$c/" TMP="$c" TEMP="$c" XDG_CACHE_HOME="$c" HF_HOME="$c" NUMBA_CACHE_DIR="$c" MPLCONFIGDIR="$c" TIKTOKEN_CACHE_DIR="$c" HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 RAYON_NUM_THREADS=1 LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin:/opt/homebrew/bin 离线分区=实测记录 /Users/本机用户/Desktop/视频日记/运行环境/venv/bin/python -IB "$r/程序/$p.py" "$1"
