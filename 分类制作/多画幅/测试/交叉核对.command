#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室/分类制作/多画幅' ]] || exit 2
for dir in 脚本 资料 缓存 运行记录 成片 复核 测试; do
  [[ -d "$dir" && ! -L "$dir" ]] || exit 2
done
rule='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'/缓存") (subpath "'$R'/运行记录") (subpath "'$R'/成片") (subpath "'$R'/复核") (subpath "'$R'/测试") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
exec /usr/bin/sandbox-exec -p "$rule" /usr/bin/env -i HOME="$R/缓存" TMPDIR="$R/缓存" TMP="$R/缓存" TEMP="$R/缓存" XDG_CACHE_HOME="$R/缓存" XDG_CONFIG_HOME="$R/缓存" XDG_DATA_HOME="$R/缓存" PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 UV_THREADPOOL_SIZE=1 RAYON_NUM_THREADS=1 多画幅隔离=启用 "$R/../../运行依赖/调度环境/bin/python" -B -s "$R/测试/成片交叉核对.py" "$@"
