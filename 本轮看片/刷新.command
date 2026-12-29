#!/bin/zsh -f
set -eu
R="${0:A:h}"
cd "$R/.."
[[ "$R" == "$PWD/本轮看片" && ! -L "$R" ]] || exit 1
for name in 记录 程序 测试 封面 资料预览 缓存 缓存/临时 缓存/主目录 缓存/工具; do
  [[ -d "$R/$name" && ! -L "$R/$name" ]] || { echo "目录异常：$name"; exit 1; }
done
(( $# <= 1 )) || exit 2
policy='(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "'$R'") (literal "/dev/null") (literal "/dev/tty"))'
case "${1:-}" in
  '') entry="$R/程序/生成.py";;
  --测试) entry="$R/测试/收录测试.py";;
  --复核) entry="$R/测试/复核.py";;
  *) echo "仅支持刷新、--测试 或 --复核"; exit 2;;
esac
/usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i PATH="/opt/homebrew/bin:/usr/bin:/bin" HOME="$R/缓存/主目录" TMPDIR="$R/缓存/临时" XDG_CACHE_HOME="$R/缓存/工具" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 "$PWD/运行依赖/调度环境/bin/python" -B "$entry"
