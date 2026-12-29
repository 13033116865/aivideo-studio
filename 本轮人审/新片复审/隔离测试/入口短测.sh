#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}/.."
r="$PWD"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/本轮人审/新片复审' && ! -L 隔离测试 ]] || exit 2
python3 -IB 程序/收录.py --核验
o=$(mktemp -d "$r/隔离测试/入口XXXXXX")
c="$o/临时"
mkdir "$c"
print -r -- "$o"
shasum -a 256 新片复审.html 统一入口.html 收录证据.json 隔离测试/{入口观察.js,入口视图.m} > "$o/摘要.txt"
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$o'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$c" CFFIXED_USER_HOME="$c" TMPDIR="$c/" XDG_CACHE_HOME="$c" LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin /bin/zsh -f -c '
set -eu
cd "$HOME"

/Library/Developer/CommandLineTools/usr/bin/clang -fobjc-arc -fno-modules -isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk -framework Cocoa -framework WebKit "$1/隔离测试/入口视图.m" -o 本机验证
for i in 0 1; do
 echo "{\"index\":$i}" > "../计划$i.json"
 ./本机验证 "$1/统一入口.html" "$HOME/../计划$i.json" "$1/隔离测试/入口观察.js" > "../观测$i.json"
done
' 启动 "$r" 2>"$o/运行日志.txt"
