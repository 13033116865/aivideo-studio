#!/bin/zsh
set -eu
cd "$(dirname "$0")"
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/企业宣传' ]] || exit 2
for d in 制作 制作/镜头 测试 素材 交付 缓存 缓存/主目录 缓存/临时 缓存/工具 复核; do
  [[ -d "$d" && ! -L "$d" ]] || { echo "工作区链接或缺失 $d" >&2; exit 2; }
done
[[ -f 制作/入口.py && ! -L 制作/入口.py ]] || exit 2
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/交付") (subpath "'$R'/缓存") (subpath "'$R'/复核") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/缓存/主目录" TMPDIR="$R/缓存/临时" TMP="$R/缓存/临时" TEMP="$R/缓存/临时" XDG_CACHE_HOME="$R/缓存/工具" XDG_CONFIG_HOME="$R/缓存/主目录" XDG_DATA_HOME="$R/缓存/主目录" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 LANGSMITH_TRACING=false NO_PROXY=localhost,127.0.0.1 企业隔离=启用 "$R/../../运行依赖/调度环境/bin/python" -B "$R/制作/入口.py" "$@"
