#!/bin/zsh
set -eu
cd -P -- "${0:h}"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/教育教学' && ! -L 校验.command ]] || { echo "拒绝工作区重定向" >&2; exit 2; }
for d in 只读校验 程序 练习资料; do
  [[ -d "$d" && ! -L "$d" ]] || { echo "核验目录异常" >&2; exit 2; }
done
for f in 只读校验/检查.py 程序/基础.py 程序/教学.py 程序/入口.py; do
  [[ -f "$f" && ! -L "$f" ]] || { echo "核验代码缺失或重定向" >&2; exit 2; }
done
policy='(version 1)(allow default)(deny file-write*)(deny network*)(deny file-read-data (subpath "'$R'/生产任务") (subpath "'$R'/验证记录"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存/主目录" TMPDIR="$R/隔离缓存/临时" XDG_CACHE_HOME="$R/隔离缓存/缓存" LANG=zh_CN.UTF-8 PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" PYTHONDONTWRITEBYTECODE=1 LANGSMITH_TRACING=false OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 课堂只读=启用 "$R/../../运行依赖/调度环境/bin/python" -I -B "$R/只读校验/检查.py" "$@"
