#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}/.."
r="$(pwd -P)"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核' ]] || exit 2
c="$r/运行缓存"
exec /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny file-write*)(allow file-write* (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))' /usr/bin/env -i \
  HOME="$c" TMPDIR="$c" PATH=/usr/bin:/bin:/opt/homebrew/bin LANG=zh_CN.UTF-8 离线分区=实测记录 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 HF_HUB_OFFLINE=1 \
  /Users/本机用户/Desktop/视频日记/运行环境/venv/bin/python -I -B "$r/说明/补充检查.py"
