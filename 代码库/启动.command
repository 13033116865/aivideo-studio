#!/bin/zsh
set -eu
set -o pipefail
cd "$(dirname "$0")/.."
R="$(pwd -P)"
[[ "$R" == '/Users/本机用户/Desktop/自动化视频与发布/智能视频工作室' ]] || { echo "项目物理路径不匹配"; exit 2; }
for d in 临时文件 代码库 运行依赖 技术验证 产出视频 测试案例 临时文件/暂存 临时文件/隔离主目录 临时文件/工具缓存 临时文件/工具配置 临时文件/工具数据; do
  [[ -d "$d" && ! -L "$d" ]] || { echo "根目录不安全 $d"; exit 2; }
done
PY="$R/运行依赖/调度环境/bin/python"
[[ -x "$PY" && -x /usr/bin/sandbox-exec ]] || { echo "需要项目解释器与 macOS sandbox-exec"; exit 2; }
# 仅子进程可写项目，保留回环用于渲染，禁止外部 IP 和指定的本地模型端口。
policy='(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "'$R'") (literal "/dev/null") (literal "/dev/tty"))(deny network-outbound (remote ip "*:*"))(allow network-outbound (remote ip "localhost:*"))(deny network-outbound (remote ip "localhost:11434") (remote ip "localhost:1234") (remote ip "localhost:8188") (remote ip "localhost:8000"))'
exec /usr/bin/sandbox-exec -p "$policy" /usr/bin/env -i \
  HOME="$R/临时文件/隔离主目录" TMPDIR="$R/临时文件/暂存" TMP="$R/临时文件/暂存" TEMP="$R/临时文件/暂存" \
  XDG_CACHE_HOME="$R/临时文件/工具缓存" XDG_CONFIG_HOME="$R/临时文件/工具配置" XDG_DATA_HOME="$R/临时文件/工具数据" \
  PATH="/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/nodejs_wheel/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
  工作室隔离=启用 LANG=zh_CN.UTF-8 PYTHONDONTWRITEBYTECODE=1 LANGSMITH_TRACING=false NO_PROXY=localhost,127.0.0.1 \
  "$PY" -B "$R/代码库/工作室.py" "$@"
