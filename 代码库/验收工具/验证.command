#!/bin/zsh
set -eu
cd "$(dirname "$0")/../.."
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室' && ! -L 技术验证 && ! -L 测试案例 && ! -L 产出视频 ]] || exit 2
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i  HOME="$R/临时文件/隔离主目录" TMPDIR="$R/临时文件/暂存" XDG_CACHE_HOME="$R/临时文件/工具缓存"  LANG=zh_CN.UTF-8 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software  PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"  "$R/运行依赖/调度环境/bin/python" -B "$R/代码库/验收工具/验证.py" "$@"
