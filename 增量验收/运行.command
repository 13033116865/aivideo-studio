#!/bin/zsh -f
set -eu
R="${0:A:h}"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/增量验收' && "${0:a:h}" == "$R" && ! -L "$0" ]] || exit 2
cd -P -- "$R/.."
for d in 运行隔离 复验记录 预期封存; do [[ -d "$R/$d" && ! -L "$R/$d" ]] || exit 2; done
case "${1:-}" in
  --播放) 主=播放.py ;;
  --复验) 主=验片.py ;;
  --反例) 主=反例.py ;;
  --抽帧) 主=抽帧.py ;;
  *) print -u2 -- '用法：zsh 增量验收/运行.command --复验 或 --播放 或 --反例 或 --抽帧（均不制作）'; exit 2 ;;
esac
[[ $# == 1 && -f "$R/$主" && ! -L "$R/$主" ]] || exit 2
policy='(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "'$R'/运行隔离") (subpath "'$R'/复验记录") (literal "/dev/null") (literal "/dev/tty"))'
X="$R/运行隔离"
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$X" TMPDIR="$X/" TMP="$X/" TEMP="$X/" XDG_CACHE_HOME="$X" PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$R/../运行依赖/调度环境/bin/python" -I -B "$R/$主"
