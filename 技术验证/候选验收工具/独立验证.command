#!/bin/zsh
set -eu
cd "$(dirname "$0")/../.."
R="$(pwd -P)"
D="$R/技术验证/候选验收工具"
T="$D/独立运行"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室' && ! -L 技术验证 && ! -L "$D" && ! -L "$T" && ! -L 产出视频 ]] || exit 2
mkdir -p "$T"
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$T'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i HOME="$T" TMPDIR="$T" XDG_CACHE_HOME="$T" LANG=zh_CN.UTF-8 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SDL_RENDER_DRIVER=software PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" "$R/运行依赖/调度环境/bin/python" -B "$D/独立验证.py" 任务989dc4a9f8324cd2bb3dfade315f49e2
