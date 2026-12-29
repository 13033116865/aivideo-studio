#!/bin/zsh
set -eu
cd -P -- "${0:h}"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/学习迭代' && ! -L 运行.command ]] || exit 2
for d in 程序 候选规则 基准 历史批次 隔离缓存 测试 资料; do
  [[ -d "$d" && ! -L "$d" ]] || { echo "目录异常" >&2; exit 2; }
done
for f in 程序/*.py 候选规则/*.py(N) 测试/*.py(N); do
  [[ -f "$f" && ! -L "$f" ]] || exit 2
done
policy='(version 1)(allow default)(deny file-write*)(deny network*)(deny file-read* (subpath "'${R:h}'/质量评测/隔离演练"))'
case "${1:-}" in
  基线|重建|测试|撤销|复验)
   policy="$policy"'(allow file-write* (subpath "'$R'/历史批次") (literal "/dev/null"))' ;;
esac
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存" TMPDIR="$R/隔离缓存" LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin OPENBLAS_NUM_THREADS=1 评测区=正式记录 学习隔离=启用 "$R/../运行依赖/调度环境/bin/python" -I -B "$R/程序/入口.py" "$@"
