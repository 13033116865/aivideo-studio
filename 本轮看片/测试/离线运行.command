#!/bin/zsh -f
set -eu
R="${0:A:h:h}"
cd "$R/.."
[[ "$R" == "$PWD/本轮看片" && ! -L "$R" ]] || exit 1
for name in 记录 缓存 缓存/临时 缓存/主目录 缓存/工具 测试; do
  [[ -d "$R/$name" && ! -L "$R/$name" ]] || exit 1
done
zmodload zsh/system
zsystem flock -t 0 -f lock "$R/测试/浏览器.cjs" || { echo "已有本轮浏览器实测，跳过"; exit 1; }
if pgrep -f '(制作工作台|工作台升级)/隔离测试/浏览器验证[.]cjs' >/dev/null; then
  echo "工作台正在验证，请错峰执行"; exit 1
fi
# macOS 的 Chrome 子进程需自行初始化 Seatbelt。保留原生沙箱，使用专属临时目录和浏览器离线模式。
/usr/bin/env -i PATH="/Library/Frameworks/Python.framework/Versions/3.12/bin:/opt/homebrew/bin:/usr/bin:/bin" HOME="$R/缓存/主目录" TMPDIR="$R/缓存/临时" XDG_CACHE_HOME="$R/缓存/工具" LANG=zh_CN.UTF-8 node "$R/测试/浏览器.cjs" "$@"
