#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")/.."
R="$(pwd -P)"
Q="$R/质量评测"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室' ]] || exit 2
for d in 质量评测 质量评测/{正式记录,隔离演练,测试,程序} 代码库 知识库 运行依赖; do
  [[ -d "$d" && ! -L "$d" ]] || exit 2
done
area="正式记录"
case "${1:-}" in
  演练|轻声演练|自测|核查演练) area="隔离演练" ;;
esac
# 两个写入区互斥，禁用 IP 连接和用户环境中的工具覆盖。
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$Q'/'$area'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i \
  HOME="$Q/$area" TMPDIR="$Q/$area" LANG=zh_CN.UTF-8 PATH=/opt/homebrew/bin:/usr/bin:/bin \
  OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 评测区="$area" \
  "$R/运行依赖/调度环境/bin/python" -I -B "$Q/程序/入口.py" "$@"
