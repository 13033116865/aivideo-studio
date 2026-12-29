#!/bin/zsh -f
set -euo pipefail
cd -P "${0:A:h}/.."
r="$PWD"
[[ "$r" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/听写复核/回听补验' && ! -L "$0" && ! -L 程序 && ! -L 实播记录 && ! -L 独立页 ]] || exit 2
[[ "$#" == 1 && ( "$1" == 原页 || "$1" == 修订 || "$1" == 跨片 || "$1" == 补测 ) ]] || exit 2
o=$(mktemp -d "$r/实播记录/${1}XXXXXX")
c="$o/临时"
mkdir "$c"
print -r -- "$o"
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$o'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(deny network-inbound (local ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$c" CFFIXED_USER_HOME="$c" TMPDIR="$c/" XDG_CACHE_HOME="$c" LANG=zh_CN.UTF-8 PATH=/usr/bin:/bin:/opt/homebrew/bin \
  /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 -IB "$r/程序/补验.py" "$1" "$o"
