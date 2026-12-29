#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}/.."
r="$PWD"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核/新片双片' && ! -L 测试记录 ]] || exit 2
/bin/zsh -f 程序/离线.sh 核查
o=$(mktemp -d "$r/测试记录/实播XXXXXX")
c="$o/临时"
mkdir "$c"
print -r -- "$o"
shasum -a 256 双片回听.html 自动核对.json 测试记录/播放计划.json 程序/{观察.js,独立视图.m} > "$o/摘要.txt"
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$o'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$c" CFFIXED_USER_HOME="$c" TMPDIR="$c/" XDG_CACHE_HOME="$c" LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin /bin/zsh -f -c '
set -eu
cd "$HOME"

/Library/Developer/CommandLineTools/usr/bin/clang -fobjc-arc -fno-modules -isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk -framework Cocoa -framework WebKit "$1/程序/独立视图.m" -o 本机验证
./本机验证 "$1/双片回听.html" "$1/测试记录/播放计划.json" "$1/程序/观察.js" > ../观测.json
' 启动 "$r" 2>"$o/运行日志.txt"
