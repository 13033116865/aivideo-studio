#!/bin/zsh
set -eu
cd -P "$(dirname "$0")"
R="$PWD"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/开源研读' ]] || exit 2
for d in 程序 程序/镜头 资料 作品 运行记录 隔离缓存 隔离缓存/主目录 隔离缓存/临时 隔离缓存/工具; do
  [[ -d "$d" && ! -L "$d" ]] || exit 2
done
net='(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:7897") (remote ip "localhost:1234") (remote ip "localhost:11434") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
if [[ "${1:-}" == 研读 && " $* " == *" --联网 "* ]]; then
  net='(allow network-outbound (remote ip "localhost:7897"))'
fi
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/运行记录") (subpath "'$R'/资料") (subpath "'$R'/作品") (subpath "'$R'/隔离缓存") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))'$net
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$R/隔离缓存/主目录" TMPDIR="$R/隔离缓存/临时" TMP="$R/隔离缓存/临时" TEMP="$R/隔离缓存/临时" XDG_CACHE_HOME="$R/隔离缓存/工具" XDG_CONFIG_HOME="$R/隔离缓存/主目录" XDG_DATA_HOME="$R/隔离缓存/主目录" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 NO_PROXY=localhost,127.0.0.1 STUDIO_PRIVATE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 "$R/../运行依赖/调度环境/bin/python" -IB "$R/程序/入口.py" "$@"
