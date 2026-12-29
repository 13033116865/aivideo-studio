#!/bin/zsh
set -eu
cd "$(dirname "$0")"
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/画中画' && -f 校验.py && ! -L 校验.py && ! -L 程序 && ! -L 素材 && ! -L 生产任务 && ! -L 隔离缓存 ]] || exit 2
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (literal "/dev/null") (literal "/dev/tty"))(deny network*)'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存/主目录" TMPDIR="$R/隔离缓存/临时" TMP="$R/隔离缓存/临时" TEMP="$R/隔离缓存/临时" XDG_CACHE_HOME="$R/隔离缓存/工具" PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 LANGSMITH_TRACING=false OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 画中画预检=只读 "$R/../../运行依赖/调度环境/bin/python" -I -B "$R/校验.py" "$@"
